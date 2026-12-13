#!/usr/bin/env python3
"""Cricket's bounded public CFP collection, agent assessment and private outbox."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import fcntl
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

from telegram_notifications import NotificationError, NoRedirect, Telegram, read_config, read_private, send, write_private

ROOT = Path.home() / '.local/state/herd-runtime/cricket'
PROFILE = Path.home() / '.config/herd/cricket/profile.json'
TELEGRAM = Path.home() / '.config/herd/telegram/config.json'
MADRID = ZoneInfo('Europe/Madrid')
FEED = 'https://developers.events/all-cfps.json'
TOPICS = ['general', 'devops', 'leadership', 'data']
ALLOWED_HOSTS = {'developers.events', 'raw.githubusercontent.com', 'sessionize.com'}
DEFAULT_PROFILE = {
    'name': 'Juan G. Carmona',
    'topics': ['artificial intelligence', 'generative ai', 'agentic', 'llm', 'ai agents',
               'software engineering', 'software development', 'developer experience',
               'platform engineering', 'product engineering', 'devops', 'architecture',
               'spec-driven', 'workflows'],
    'interests': ['Applied AI', 'AI-assisted software engineering and its future',
                  'Agent platforms and workflows', 'Software product engineering',
                  'Agentic platform engineering', 'Product Definition as Code'],
    'publicSources': ['https://jgcarmona.com/', 'https://jgcarmona.com/blog/'],
    'preferences': {'geography': 'unspecified; do not infer travel willingness',
                    'languages': 'English and Spanish writing; event language must be checked',
                    'travelBudget': 'unknown', 'availability': 'unknown'},
    'basis': 'Owner conversation on 2026-12-12 and public writing index; editable, not a complete biography.'
}


def now_utc():
    return datetime.now(timezone.utc)


def public_url(url):
    value = urllib.parse.urlsplit(url)
    if (value.scheme != 'https' or value.hostname not in ALLOWED_HOSTS
            or value.username or value.password or value.port not in (None, 443)):
        raise ValueError('Public source outside the fixed HTTPS source allowlist.')
    if value.hostname == 'sessionize.com' and not re.fullmatch(r'/[A-Za-z0-9_-]+/?', value.path):
        raise ValueError('Only public Sessionize event paths are permitted.')
    return urllib.parse.urlunsplit(('https', value.hostname, value.path, '', ''))


def fetch(url, limit=8_000_000):
    request = urllib.request.Request(public_url(url), headers={'User-Agent': 'Herd-Cricket/1.0 (CFP discovery; read-only)'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=12) as response:
        raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Public source exceeded its response limit.')
    return raw


def canonical_cfp(url):
    value = urllib.parse.urlsplit(url)
    if value.hostname != 'sessionize.com':
        return None
    return public_url('https://sessionize.com' + value.path.rstrip('/') + '/')


def fit_score(text, topics):
    lowered = text.casefold()
    return sum(bool(re.search(r'(?<!\w)' + re.escape(topic.casefold()) + r'(?!\w)', lowered)) for topic in topics)


def wire_size(value):
    """Conservatively bound default .NET JSON escaping without relaxing its encoder."""
    if isinstance(value, str):
        return 2 + sum(1 if char.isascii() and (char.isalnum() or char in ' .-_/,:')
                       else 6 * (len(char.encode('utf-16-le')) // 2) for char in value)
    if isinstance(value, list):
        return 2 + sum(wire_size(item) for item in value) + max(0, len(value) - 1)
    if isinstance(value, dict):
        return 2 + sum(wire_size(key) + 1 + wire_size(item) for key, item in value.items()) + max(0, len(value) - 1)
    return len(json.dumps(value))


class PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def verify_primary(candidate, raw, current):
    html = raw.decode('utf-8', errors='replace')
    # Sessionize renders the closing instant independently of the visitor timezone.
    close = re.search(r'Closing time in your timezone.{0,500}?data-date="([^"|]+)\|', html, re.S)
    if not close:
        raise ValueError('No unambiguous primary CFP closing instant.')
    deadline = parsedate_to_datetime(close.group(1))
    if deadline.tzinfo is None:
        raise ValueError('Primary CFP closing timezone is unknown.')
    deadline = deadline.astimezone(timezone.utc)
    if deadline <= current:
        return None
    parser = PageText()
    parser.feed(html)
    text = ' '.join(' '.join(parser.parts).split())
    if 'Submit a session' not in text:
        raise ValueError('Primary CFP submission availability is unverified.')
    text = text.split('Log in with your preferred account')[0]
    return dict(candidate, deadline=deadline.isoformat(), verifiedAt=current.isoformat(),
                excerpt=text[:4200], provenance='primary Sessionize CFP page; deadline is an exact UTC instant')


def collect(profile, current, get=fetch, known=frozenset(), dismissed=frozenset()):
    candidates = {}
    sources = []

    def put(url, name, location, dates, source):
        cfp = canonical_cfp(url)
        if cfp is None:
            return
        key = hashlib.sha256(cfp.encode()).hexdigest()[:20]
        if key in dismissed:
            return
        candidates.setdefault(key, {'id': key, 'name': str(name)[:160], 'url': cfp,
                                     'location': str(location)[:160], 'eventDates': dates,
                                     'discoverySource': source})

    urls = [FEED] + [f'https://raw.githubusercontent.com/tech-conferences/conference-data/main/conferences/{year}/{topic}.json'
                    for year in (current.year, current.year + 1) for topic in TOPICS]
    for url in urls:
        try:
            entries = json.loads(get(url))
            if not isinstance(entries, list) or len(entries) > 15000:
                raise ValueError('Invalid discovery feed.')
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                try:
                    if url == FEED:
                        # Index deadlines are discovery hints, not verified closing times.
                        if entry.get('untilDate', 0) < (current.timestamp() - 86400) * 1000:
                            continue
                        event = entry['conf']
                        if not isinstance(event, dict):
                            continue
                        put(entry['link'], event['name'], event.get('location', 'unknown'),
                            event.get('date', []), url)
                    elif entry.get('cfpUrl') and entry.get('cfpEndDate', '') >= current.date().isoformat():
                        put(entry['cfpUrl'], entry['name'], ', '.join(filter(None, [entry.get('city'), entry.get('country')])),
                            [entry.get('startDate'), entry.get('endDate')], url)
                except (KeyError, TypeError, ValueError):
                    continue
            sources.append({'url': url, 'status': 'read', 'observedAt': current.isoformat()})
        except urllib.error.HTTPError as error:
            sources.append({'url': url, 'status': 'absent' if error.code == 404 else 'unavailable'})
        except (OSError, ValueError, NotificationError):
            sources.append({'url': url, 'status': 'unavailable'})
    if not any(s['status'] == 'read' for s in sources):
        raise ValueError('All discovery sources are unavailable.')
    # Bound total requests, with a rotating tail so broad event names do not starve.
    ordered = sorted(candidates.values(), key=lambda c: (-fit_score(c['name'], profile['topics']), c['id']))
    high = ordered[:12]
    tail = ordered[12:]
    if tail:
        offset = (current.toordinal() * 8) % len(tail) if hasattr(current, 'toordinal') else 0
        high += (tail + tail)[offset:offset + min(8, len(tail))]
    verified = []
    verified_pages = 0
    for candidate in high:
        try:
            result = verify_primary(candidate, get(candidate['url'], limit=1_000_000), current)
            verified_pages += 1
            if result and (result['id'], result['deadline']) not in known:
                score = fit_score(result['excerpt'], profile['topics'])
                if score:
                    verified.append(dict(result, topicMatches=score))
        except (OSError, ValueError, NotificationError):
            sources.append({'url': candidate['url'], 'status': 'primary-unverified'})
    if high and not verified_pages:
        raise ValueError('All attempted primary CFP verifications failed; this is not an empty result.')
    verified.sort(key=lambda c: (-c['topicMatches'], c['deadline'], c['id']))
    snapshot = {'observedAt': current.isoformat(), 'profile': profile,
                'opportunities': verified[:6], 'sources': sources,
                'coverage': 'Two public discovery indexes; at most 20 primary Sessionize CFP pages per run. Other platforms are not verified in this slice.'}
    # Keep tool output within the existing gateway/model input budget.
    while wire_size(snapshot) > 30000 and snapshot['opportunities']:
        snapshot['opportunities'].pop()
    if wire_size(snapshot) > 30000:
        raise ValueError('Speaker profile and source metadata exceed the snapshot budget.')
    return snapshot


def recommendations(answer, snapshot):
    text = answer.strip()
    if text.startswith('```json') and text.endswith('```'):
        text = text[7:-3].strip()
    value = json.loads(text)
    if not isinstance(value, dict) or set(value) != {'recommendations'}:
        raise ValueError('Invalid Cricket assessment object.')
    rows = value['recommendations']
    if not isinstance(rows, list) or len(rows) > 3:
        raise ValueError('Invalid Cricket recommendation count.')
    allowed = {entry['id']: entry for entry in snapshot['opportunities']}
    seen = set()
    result = []
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {'id', 'reason', 'proposalTitle'}
                or not isinstance(row['id'], str) or row['id'] not in allowed or row['id'] in seen
                or any(not isinstance(row[k], str) or not row[k].strip() or len(row[k]) > cap * 2
                       for k, cap in [('reason', 280), ('proposalTitle', 140)])):
            raise ValueError('Unsupported Cricket recommendation.')
        seen.add(row['id'])
        def shorten(text, cap):
            text = ' '.join(text.split())
            return text if len(text) <= cap else text[:cap - 1].rsplit(' ', 1)[0] + '…'
        result.append(dict(allowed[row['id']], reason=shorten(row['reason'], 280),
                           proposalTitle=shorten(row['proposalTitle'], 140)))
    return result


@contextmanager
def private_state(root):
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    if root.is_symlink() or root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        raise ValueError('Cricket state must be private operator storage.')
    with (root / 'operation.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with closing(sqlite3.connect(root / 'opportunities.sqlite')) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS runs (day TEXT PRIMARY KEY, completed TEXT, status TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS notices (id TEXT, deadline TEXT, payload TEXT, delivered TEXT, retryAt TEXT, PRIMARY KEY(id,deadline))')
            db.execute('CREATE TABLE IF NOT EXISTS dismissals (id TEXT PRIMARY KEY)')
            db.execute('CREATE TABLE IF NOT EXISTS alerts (day TEXT PRIMARY KEY, delivered TEXT)')
            yield db


def research(root, profile_path, agent_url, current, get=fetch, assess=None):
    profile = read_private(profile_path)
    if (not isinstance(profile, dict) or not isinstance(profile.get('topics'), list)
            or not profile['topics'] or len(profile['topics']) > 40
            or any(not isinstance(t, str) or not 1 <= len(t) <= 80 for t in profile['topics'])):
        raise ValueError('Invalid speaker profile topics.')
    day = current.astimezone(MADRID).date().isoformat()
    with private_state(root) as db:
        if db.execute('SELECT 1 FROM runs WHERE day=? AND status=?', (day, 'completed')).fetchone():
            print('Cricket already completed today; no new model call.')
            return
        dismissed = {r[0] for r in db.execute('SELECT id FROM dismissals')}
        known = set(db.execute('SELECT id,deadline FROM notices'))
        snapshot = collect(profile, current, get, known, dismissed)
        # Dismissed opportunities cannot reenter model context or a later outbox.
        snapshot['opportunities'] = [r for r in snapshot['opportunities'] if r['id'] not in dismissed]
        write_private(root / 'snapshot.json', snapshot)
        selected = []
        if snapshot['opportunities']:
            if assess is None:
                if agent_url != 'http://192.168.0.3:17645':
                    raise ValueError('Only the configured local Cricket console is supported.')
                request = urllib.request.Request(agent_url + '/api/chat',
                    data=json.dumps({'message': 'Read conferences.opportunities.read on bastion, resource conferences. Evaluate the current profile and verified CFPs. Return only the recommendations JSON required by your instructions, at most three. No external actions.'}).encode(),
                    headers={'Content-Type': 'application/json'})
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
                with opener.open(request, timeout=200) as response:
                    assessment = json.loads(response.read(32000))
            else:
                assessment = assess()
            selected = recommendations(assessment['answer'], snapshot)
        for row in selected:
            db.execute('INSERT OR IGNORE INTO notices(id,deadline,payload) VALUES(?,?,?)',
                       (row['id'], row['deadline'], json.dumps(row, ensure_ascii=False)))
        write_private(root / 'last-research.json', {'completedAt': now_utc().isoformat(),
                      'verifiedCandidates': len(snapshot['opportunities']), 'recommended': len(selected),
                      'sourceIssues': [s for s in snapshot['sources'] if s['status'] not in ('read', 'absent')],
                      'coverage': snapshot['coverage']})
        db.execute('INSERT OR REPLACE INTO runs VALUES(?,?,?)', (day, current.isoformat(), 'completed'))
        db.execute('UPDATE alerts SET delivered=? WHERE day=? AND delivered IS NULL', ('recovered', day))
    print(f'Cricket completed: {len(snapshot["opportunities"])} verified candidates; {len(selected)} recommendations queued.')


def notify(root, config_path, current, client=None):
    # Night research never invokes this path. Morning timer retries within daytime.
    if not 9 <= current.astimezone(MADRID).hour < 22:
        print('Cricket quiet hours; notifications remain queued.')
        return
    config = read_config(config_path)
    client = client or Telegram(config['botToken'])
    with private_state(root) as db:
        failures = db.execute('SELECT day FROM alerts WHERE delivered IS NULL ORDER BY day DESC LIMIT 1').fetchall()
        for (day,) in failures:
            send(config, client, f'🦗 Cricket · La búsqueda del {day} no pudo completarse. '
                 'No puedo afirmar que no haya convocatorias. El fallo está registrado en Bastion; no se ha enviado ninguna candidatura.')
            db.execute('UPDATE alerts SET delivered=? WHERE delivered IS NULL', (current.isoformat(),))
            db.commit()
        pending = db.execute('SELECT id,deadline,payload FROM notices WHERE delivered IS NULL AND (retryAt IS NULL OR retryAt<=?) AND id NOT IN (SELECT id FROM dismissals) ORDER BY deadline LIMIT 6', (current.isoformat(),)).fetchall()
        sent = 0
        for identity, deadline, payload in pending:
            if sent == 3:
                break
            row = json.loads(payload)
            closes = datetime.fromisoformat(deadline)
            if closes <= current:
                db.execute('UPDATE notices SET delivered=? WHERE id=? AND deadline=?', ('expired', identity, deadline))
                continue
            # Refresh the primary deadline before disclosing a potentially stale CFP.
            try:
                verified = verify_primary(row, fetch(row['url'], limit=1_000_000), current)
            except (OSError, ValueError, NotificationError):
                db.execute('UPDATE notices SET retryAt=? WHERE id=? AND deadline=?',
                           ((current + timedelta(hours=1)).isoformat(), identity, deadline))
                db.commit()
                continue
            if verified is None or verified['deadline'] != deadline:
                db.execute('UPDATE notices SET delivered=? WHERE id=? AND deadline=?', ('changed-or-closed', identity, deadline))
                continue
            local = closes.astimezone(MADRID).strftime('%d/%m/%Y %H:%M Europe/Madrid')
            text = (f'🦗 Cricket · Conferencias\n{row["name"]}\n{row["location"]}\nCierre: {local}\n\n'
                    f'Encaje sugerido: {row["reason"]}\n\nIdea de charla: {row["proposalTitle"]}\n\n'
                    f'{row["url"]}\n\nIdioma, viajes, gastos y disponibilidad: por confirmar. '
                    f'No se ha enviado ninguna candidatura.\nRef: {identity}')
            send(config, client, text)
            sent += 1
            db.execute('UPDATE notices SET delivered=? WHERE id=? AND deadline=?', (current.isoformat(), identity, deadline))
            db.commit()
    print('Cricket daytime delivery completed.')


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['init-profile', 'research', 'notify', 'status', 'dismiss'])
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--profile', type=Path, default=PROFILE)
    p.add_argument('--telegram-config', type=Path, default=TELEGRAM)
    p.add_argument('--id')
    a = p.parse_args()
    try:
        if a.action == 'init-profile':
            if a.profile.exists():
                raise ValueError('Existing speaker profile preserved.')
            write_private(a.profile, DEFAULT_PROFILE)
            print('Private editable speaker profile initialized.')
        elif a.action == 'research':
            research(a.root, a.profile, 'http://192.168.0.3:17645', now_utc())
        elif a.action == 'notify':
            notify(a.root, a.telegram_config, now_utc())
        elif a.action == 'dismiss':
            if not a.id or not re.fullmatch('[a-f0-9]{20}', a.id):
                raise ValueError('An exact Cricket opportunity id is required.')
            with private_state(a.root) as db:
                db.execute('INSERT OR IGNORE INTO dismissals VALUES(?)', (a.id,))
            print('Opportunity dismissed; retained across future research.')
        else:
            with private_state(a.root) as db:
                print(json.dumps({'runs': db.execute('SELECT * FROM runs ORDER BY day DESC LIMIT 7').fetchall(),
                                  'pending': db.execute('SELECT id,deadline FROM notices WHERE delivered IS NULL').fetchall()}))
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, NotificationError):
        if a.action == 'research':
            try:
                with private_state(a.root) as db:
                    db.execute('INSERT OR IGNORE INTO alerts(day) VALUES(?)', (now_utc().astimezone(MADRID).date().isoformat(),))
            except (OSError, ValueError, sqlite3.Error):
                pass
        print('Cricket operation failed; no completion is claimed. Check private sources, configuration and agent health.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
