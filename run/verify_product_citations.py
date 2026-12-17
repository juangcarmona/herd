#!/usr/bin/env python3
"""Require current delivery citations without escalating unrelated model warnings."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

REPOSITORY = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=REPOSITORY)
    args = parser.parse_args()
    # The pinned provider can exit before a large piped stdout write drains.
    # A regular temporary file preserves the complete report; validation below
    # remains fail-closed and still checks every citation and diagnostic count.
    with tempfile.TemporaryFile(mode='w+') as output:
        result = subprocess.run(
            [str(REPOSITORY / 'node_modules/.bin/prodshape'), 'citations', 'verify',
             '--provider', 'openspec', '--format', 'json', '--root', str(args.root)],
            stdout=output, stderr=subprocess.PIPE, text=True, check=False,
            env={**os.environ, 'PATH': str(REPOSITORY / 'node_modules/.bin')
                 + os.pathsep + os.environ.get('PATH', '')})
        output.seek(0)
        result.stdout = output.read()
    if result.stderr:
        print(result.stderr, file=sys.stderr, end='')
    if result.returncode:
        print(result.stdout, file=sys.stderr, end='')
        return result.returncode
    try:
        report = json.loads(result.stdout)
        summary = report['summary']
        counts = ('totalDocuments', 'currentDocuments', 'bound', 'exempt',
                  'unclassified', 'totalCitations', 'current', 'stale',
                  'tampered', 'unresolved', 'errors', 'warnings')
        if report['schema'] != 'product-definition-as-code/citations-provider/v1alpha1':
            raise ValueError('unsupported provider report schema')
        if any(type(summary[key]) is not int or summary[key] < 0 for key in counts):
            raise ValueError('invalid report counts')
        valid = (
            report['provider'] == 'openspec'
            and summary['totalDocuments'] > 0
            and summary['totalDocuments'] == summary['currentDocuments']
            and summary['totalDocuments'] == summary['bound'] + summary['exempt']
            and summary['totalCitations'] == summary['current']
            and all(summary[key] == 0 for key in
                    ('unclassified', 'stale', 'tampered', 'unresolved', 'errors'))
            and all(citation['status'] == 'current' for citation in report['citations'])
            and len(report['citations']) == summary['totalCitations']
            and len(report['documents']) == summary['totalDocuments'])
    except (ValueError, KeyError, TypeError) as error:
        print(f'Invalid citation provider report: {error}', file=sys.stderr)
        return 1
    print('Product citation status: ' + json.dumps(summary, sort_keys=True))
    if not valid:
        for diagnostic in report.get('diagnostics', []):
            print(json.dumps(diagnostic, sort_keys=True), file=sys.stderr)
        print('Delivery citations must be classified and current.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
