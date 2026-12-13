#!/usr/bin/env python3
"""Build the read-only runtime catalog from the unchanged, pinned operational skills."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from verify_skills import verify

ROOT = Path(__file__).resolve().parents[1]
TEXT_EXTENSIONS = {'.md', '.txt', '.json', '.yaml', '.yml', '.csv', '.xml'}


def catalog(root=ROOT):
    verify(root)
    lock = json.loads((root / '.agents/skills.lock.json').read_text())
    if lock['source'] != 'https://github.com/juangcarmona/skills' or lock['license'] != 'MIT':
        raise ValueError('Runtime skills require the canonical MIT catalog.')
    skills = []
    for name, metadata in sorted(lock['skills'].items()):
        if name.startswith('lighthouse-') or name in ('adr', 'architecture-docs', 'writing-for-agents', 'ponytail'):
            raise ValueError('Retired or engineering-only method cannot enter runtime.')
        content = (root / '.agents/skills' / name / 'SKILL.md').read_text()
        # The reviewed catalog uses scalar single-line name/description fields.
        description = re.search(r'^description: (.+)$', content, re.M)
        declared = re.search(r'^name: (.+)$', content, re.M)
        if not description or not declared or declared[1] != name:
            raise ValueError('Unsupported reviewed skill metadata.')
        resources = []
        for path, digest in sorted(lock['files'].items()):
            if not path.startswith(name + '/') or path == name + '/SKILL.md':
                continue
            relative = path.removeprefix(name + '/')
            if 'scripts' in Path(relative).parts or Path(relative).suffix.lower() not in TEXT_EXTENSIONS:
                continue  # Scripts never enter the runtime provider.
            resources.append({'name': relative, 'content': (root / '.agents/skills' / path).read_text(), 'sha256': digest})
        skills.append({'name': name, 'version': metadata['version'], 'description': description[1],
                       'content': content, 'sha256': lock['files'][name + '/SKILL.md'],
                       'resources': resources, 'required': False})
    return {'schema': 'herd/skill-catalog/v1', 'source': lock['source'],
            'revision': lock['commit'], 'license': lock['license'], 'skills': skills}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    target = ROOT / '.state/runtime-skills.json'
    try:
        text = json.dumps(catalog(), ensure_ascii=False, indent=2) + '\n'
        if a.check:
            if not target.exists() or target.read_text() != text:
                raise ValueError('Runtime skill catalog is absent or stale; rebuild it.')
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        print('PASS: pinned read-only runtime skill catalog; no script or Lighthouse method export.')
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
