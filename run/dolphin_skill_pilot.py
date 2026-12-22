#!/usr/bin/env python3
"""Compare and switch Dolphin writing revisions in a private local pilot."""
import argparse
import copy
import datetime as dt
import fcntl
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager, redirect_stdout
from unittest.mock import patch

from build_skill_catalog import catalog
from dolphin import selections

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_process_integration import Fixture, uds

SPECIALIST = 'editorial-specialist'
SKILL_NAME = 'write-like-human'
SCHEMA = 'herd/dolphin-skill-pilot/v1'
MARKER = '## Dolphin evidence review (local candidate)'
SOURCE = ROOT / 'tests/dolphin_skill_cases.json'
NEWS_PROMPT = ('Read ai.news.read on bastion resource ai-news exactly once. '
               'Select up to three distinct important developments and return only the items JSON. '
               'Apply the bound writing skill when revising the draft. No external actions.')


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def save(path, value):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as out:
        temporary = Path(out.name)
        try:
            json.dump(value, out, ensure_ascii=False, indent=2)
            out.write('\n')
            out.flush()
            os.fsync(out.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def locked_state(path):
    if path.is_symlink() or not path.is_dir() or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise ValueError('The pilot directory must be private, owned and initialized.')
    with (path / 'pilot.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = read(path / 'pilot.json')
        if current.get('schema') != SCHEMA:
            raise ValueError('Unsupported pilot state.')
        yield current


def skill(snapshot):
    return next(row for row in snapshot['skills'] if row['name'] == SKILL_NAME)


def pinned_catalog():
    with redirect_stdout(sys.stderr):
        return catalog()


def candidate_skill(baseline, response):
    if response.startswith('```json') and response.endswith('```'):
        response = response[7:-3].strip()
    proposal = json.loads(response)
    if not isinstance(proposal, dict) or set(proposal) != {'guidance', 'reason'}:
        raise ValueError('The specialist must return guidance and reason only.')
    for field, limit in [('guidance', 1100), ('reason', 480)]:
        value = proposal[field]
        if (not isinstance(value, str) or not value.strip() or len(value.encode()) > limit
                or any(not ch.isprintable() and ch != '\n' for ch in value)):
            raise ValueError('Invalid specialist text.')
    guidance = proposal['guidance'].strip()
    if any(token in guidance for token in ('```', '://', '<', '>', MARKER)):
        raise ValueError('The candidate can contain only plain editorial guidance.')
    content = f"{baseline['content'].rstrip()}\n\n{MARKER}\n\n{guidance}\n"
    return {**baseline, 'version': f"{baseline['version']}-pilot.{digest(content)[:10]}",
            'content': content, 'sha256': digest(content)}, proposal['reason']


def case_snapshot(case):
    return {'observedAt': now(), 'articles': [
        {**article, 'url': 'https://example.invalid/' + article['id']} for article in case['articles']]}


def grade(answer, case):
    try:
        items = selections(answer, case_snapshot(case))
    except (ValueError, KeyError):
        return ['invalid-edition'], []
    expected = case['expected']
    rows = {item['id']: item for item in items}
    failures = []
    editorial = []
    if set(expected) != set(rows):
        failures.append('wrong-selection')
    for article_id in rows.keys() & expected.keys():
        item = rows[article_id]
        prose = f"{item['displayTitle']} {item['summary']}"
        for pattern in expected[article_id]['require']:
            if not re.search(pattern, prose, re.IGNORECASE):
                failures.append(f'missing:{pattern}')
        for pattern in expected[article_id]['forbid']:
            if re.search(pattern, prose, re.IGNORECASE):
                failures.append(f'unsupported:{pattern}')
        for rule in expected[article_id].get('conditional', []):
            for sentence in re.split(r'[.!?]\s+', item['displayTitle'] + '. ' + item['summary']):
                if re.search(rule['detail'], sentence, re.IGNORECASE):
                    if re.search(rule['supportedContext'], sentence, re.IGNORECASE):
                        editorial.append(f'secondary:{rule["detail"]}')
                    else:
                        failures.append(f'unsupported:{rule["detail"]}')
    return failures, editorial


@contextmanager
def local_model(expected_requests):
    """Private fixture adapter for the approved provider's explicit no-reasoning option."""
    receipts = []

    class Adapter(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if self.path != '/v1/chat/completions' or len(receipts) >= expected_requests:
                self.send_error(429)
                return
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 96 * 1024:
                self.send_error(413)
                return
            receipt = {}
            receipts.append(receipt)
            connection = HTTPConnection('127.0.0.1', 12415, timeout=24)
            try:
                payload = json.loads(self.rfile.read(size))
                if payload['model'] != 'qwen4-ninfer' or payload.get('stream'):
                    raise ValueError('Unexpected local completion profile.')
                payload.update(reasoning_effort='none', max_tokens=512)
                payload.pop('max_completion_tokens', None)
                if expected_requests == 1:
                    payload['response_format'] = {'type': 'json_object'}
                connection.request('POST', '/v1/chat/completions', json.dumps(payload),
                                   {'Content-Type': 'application/json'})
                response = connection.getresponse()
                body = response.read(256 * 1024 + 1)
                if response.status != 200 or len(body) > 256 * 1024:
                    raise ValueError('Local completion unavailable.')
                result = json.loads(body)
                receipt.update(finishReason=result['choices'][0]['finish_reason'], usage=result.get('usage'))
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (OSError, ValueError, KeyError, IndexError):
                if not receipt:
                    self.send_error(502)
            finally:
                connection.close()

    with ThreadingHTTPServer(('127.0.0.1', 0), Adapter) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/v1', receipts
        finally:
            server.shutdown()
            thread.join()


def run_agent(name, snapshot, prompt, news=None):
    expected = 2 if name == 'dolphin' else 1
    with local_model(expected) as (endpoint, receipts):
        answer, run = run_host(name, snapshot, prompt, news, endpoint)
    required = ['tool_calls', 'stop'] if name == 'dolphin' else ['stop']
    if [row.get('finishReason') for row in receipts] != required:
        raise ValueError('The provider did not finish the bounded operation.')
    return answer, {**run, 'inference': receipts}


def run_host(name, snapshot, prompt, news, endpoint):
    """Use the same isolated AgentHost, gateway, MAF skills and local profile as the real smoke."""
    def configure(config, directory, agents):
        local = config['inferenceProfiles']['local']
        if (local['endpoint'], local['model'], local.get('apiKeyEnvironment')) != (
                'http://127.0.0.1:12415/v1', 'qwen4-ninfer', None):
            raise ValueError('This pilot requires the approved credential-free local profile.')
        local.update(endpoint=endpoint, timeoutSeconds=25)
        path = directory / 'skills.json'
        save(path, snapshot)
        config['skillCatalogFile'] = str(path)
        # Example configuration may grow. Select only the settings this pilot uses.
        keys = {'socketPath', 'stateDirectory', 'agentsDirectory', 'collectorDirectory',
                'inferenceProfiles', 'skillCatalogFile', 'principals', 'aiNewsFile'}
        for key in list(config.keys() - keys):
            del config[key]
        local_profile = config['inferenceProfiles']['local']
        config['inferenceProfiles'] = {'local': local_profile}
        if name == 'dolphin':
            save(Path(config['aiNewsFile']), news)
        else:
            folder = agents / SPECIALIST
            folder.mkdir()
            definition = read(agents / 'dolphin' / 'agent.json')
            definition.update(name=SPECIALIST, requestedCapabilities=['agents.consult'], skills=None)
            definition['budgets'].update(maxToolCalls=1, maxIterations=1, maxRunSeconds=40,
                                         maxRunsPerHour=1, maxOutputTokens=512, maxRetries=0)
            save(folder / 'agent.json', definition)
            (folder / 'instructions.md').write_text(
                'You are Herd’s editorial improvement specialist. Propose a short addendum to the '
                'writing skill below for Dolphin’s evidence-linked Spanish newsletter. Analyze the '
                'synthetic editorial incident. Generalize the lesson without mentioning individual '
                'examples or copying data. Preserve existing behavior and output format. Propose only '
                'editorial guidance, no tools, permissions, policy or runtime changes. Make it an explicit '
                'final revision checklist for both item fields. Describe which details to remove, including '
                'distractors repeated as negations and speculative numbers correctly labelled as targets. '
                'When one supported contribution is enough, make the proposed rule end the summary '
                'after its first complete sentence. Keep essential qualifiers within that sentence. '
                'The existing brief allows one sentence. Return one '
                'JSON object with exactly guidance and reason, both strings. Keep guidance below '
                '700 characters and reason below 250.\n\nCurrent skill:\n' + skill(snapshot)['content'])
            config['principals'] = [{'uid': os.getuid(), 'name': SPECIALIST, 'kind': 'agent',
                                     'nodes': ['bastion'], 'grants': []}]

    actual_identity = 'dolphin' if name == 'dolphin' else 'suricata'
    clean_env = {key: os.environ[key] for key in ('PATH', 'HOME', 'LANG') if key in os.environ}
    started = time.monotonic()
    with patch.dict(os.environ, clean_env, clear=True):
        fixture = Fixture(actual_identity, real=True, configure=configure)
    try:
        status, response = uds(fixture.socket, '/agent')
        if status != 200:
            raise ValueError('Pilot identity admission failed.')
        selected = json.loads(response)['skills']
        hashes = [item['sha256'] for item in selected]
        if hashes != ([skill(snapshot)['sha256']] if name == 'dolphin' else []):
            raise ValueError('The gateway admitted a different skill.')
        result = fixture.host(name, ['--prompt', prompt], isolated=True)
        if result.returncode:
            raise ValueError(f'{name} AgentHost failed (exit {result.returncode}). {result.stderr[:1200]}')
        audit = [json.loads(row) for row in (fixture.dir / 'control/audit.jsonl').read_text().splitlines()]
        commits = [row for row in audit if row['decision'] == 'Executed']
        requests = sum(row['capability'] == 'inference' for row in commits)
        reads = sum(row['capability'] == 'ai.news.read' for row in commits)
        expected = (2, 1) if name == 'dolphin' else (1, 0)
        if (requests, reads) != expected or any(
                row['capability'] not in {'inference', 'ai.news.read', 'run'} for row in commits):
            raise ValueError(f'{name} did not complete the exact admitted operation.')
        runs = read(fixture.dir / 'control/runs.json')
        if len(runs) != 1:
            raise ValueError('Expected exactly one ledgered run.')
        return result.stdout.strip(), dict(agent=name, executionId=next(iter(runs)),
                                          modelRequests=requests, newsReads=reads, selectedSkills=hashes,
                                          durationMs=round((time.monotonic() - started) * 1000))
    finally:
        fixture.close()


def qualify(path, propose=run_agent):
    baseline_snapshot = pinned_catalog()
    baseline = skill(baseline_snapshot)
    fixtures = read(SOURCE)
    state = {'schema': SCHEMA, 'active': baseline['sha256'], 'baseline': baseline['sha256'],
             'source': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
             'fixturesSha256': digest(SOURCE.read_text()), 'model': 'qwen4-ninfer',
             'history': [], 'phase': 'comparing'}
    # Reserve the new path before any invocation. Failed and partial evidence stays private.
    path.mkdir(mode=0o700)
    save(path / 'pilot.json', state)
    with locked_state(path):
        proposal, specialist_run = propose(SPECIALIST, baseline_snapshot, fixtures['incident'])
        save(path / 'specialist-output.json', dict(answer=proposal, **specialist_run))
        candidate, reason = candidate_skill(baseline, proposal)
        state['candidate'] = candidate['sha256']
        state['specialist'] = specialist_run
        state['reason'] = reason
        save(path / 'candidate.json', candidate)
        save(path / 'pilot.json', state)
        candidate_snapshot = copy.deepcopy(baseline_snapshot)
        skill(candidate_snapshot).update(candidate)
        rows = []
        for case in fixtures['cases']:
            for variant, snapshot in [('baseline', baseline_snapshot), ('candidate', candidate_snapshot)]:
                answer, receipt = propose('dolphin', snapshot, NEWS_PROMPT, case_snapshot(case))
                failures, editorial = grade(answer, case)
                rows.append(dict(case=case['name'], variant=variant, answer=answer,
                                 failures=failures, editorial=editorial, **receipt))
                save(path / 'comparison.json', rows)
        state['comparisonSha256'] = digest((path / 'comparison.json').read_text())
        state['scores'] = {variant: sum(not row['failures'] for row in rows if row['variant'] == variant)
                           for variant in ('baseline', 'candidate')}
        state['caseCount'] = len(fixtures['cases'])
        state['phase'] = 'qualified' if state['scores']['candidate'] == state['caseCount'] else 'rejected'
        save(path / 'pilot.json', state)
    return state


def selected_snapshot(path, state):
    snapshot = pinned_catalog()
    original = skill(snapshot)
    if original['sha256'] != state['baseline']:
        raise ValueError('The pinned baseline changed.')
    if state['active'] != state['baseline']:
        candidate = read(path / 'candidate.json')
        if (candidate['sha256'] != state['candidate'] or state['active'] != state['candidate']
                or digest(candidate['content']) != state['active']):
            raise ValueError('The active candidate changed.')
        # Only text and version may differ. The trusted baseline supplies all other fields.
        if {k: v for k, v in candidate.items() if k not in {'sha256', 'content', 'version'}} != {
                k: v for k, v in original.items() if k not in {'sha256', 'content', 'version'}}:
            raise ValueError('The candidate may change only the pinned writing guidance.')
        original.update(candidate)
    return snapshot


def change(path, state, operation, sha256):
    if operation == 'approve':
        if (state['phase'] != 'qualified' or state['active'] != state['baseline']
                or sha256 != state['candidate']):
            raise ValueError('Approval requires a qualified exact candidate and the baseline active.')
        if digest((path / 'comparison.json').read_text()) != state['comparisonSha256']:
            raise ValueError('The comparison evidence changed.')
        destination = sha256
    else:
        if state['active'] == state['baseline'] or sha256 != state['active']:
            raise ValueError('Rollback requires the exact active candidate.')
        destination = state['baseline']
    state['history'].append(dict(atUtc=now(), operation=operation, previous=state['active'], active=destination))
    state['active'] = destination
    selected_snapshot(path, state)
    save(path / 'pilot.json', state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', required=True, type=Path)
    actions = parser.add_subparsers(dest='operation', required=True)
    actions.add_parser('qualify')
    actions.add_parser('status')
    actions.add_parser('run-current')
    for operation in ('approve', 'rollback'):
        actions.add_parser(operation).add_argument('--sha256', required=True)
    args = parser.parse_args()
    path = args.directory.absolute()
    if any((parent / '.git').exists() for parent in (path.resolve(), *path.resolve().parents)):
        parser.error('Pilot state belongs outside Git.')
    try:
        if args.operation == 'qualify':
            result = qualify(path)
        else:
            with locked_state(path) as state:
                if args.operation == 'run-current':
                    case = read(SOURCE)['cases'][0]
                    answer, receipt = run_agent('dolphin', selected_snapshot(path, state),
                                                NEWS_PROMPT, case_snapshot(case))
                    failures, editorial = grade(answer, case)
                    result = dict(case=case['name'], active=state['active'], answer=answer,
                                  failures=failures, editorial=editorial, **receipt)
                else:
                    if args.operation != 'status':
                        change(path, state, args.operation, args.sha256)
                    result = state
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
