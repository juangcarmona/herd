"""Cricket's observable discovery, model-output, retention and notice contracts."""
import contextlib
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

RUN = Path(__file__).resolve().parents[1] / 'run'
sys.path.insert(0, str(RUN))
SPEC = importlib.util.spec_from_file_location('cricket', RUN / 'cricket.py')
C = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(C)
NOW = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)
URL = 'https://sessionize.com/fixture-conference/'
HTML = b'<h1>Software engineering and agentic platforms</h1><p>Closing time in your timezone</p><strong data-date="Sun, 13 Dec 2026 22:59:00 GMT|60"></strong><button>Submit a session</button>'


class CricketTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'state'
        self.profile = Path(self.temp.name) / 'config/profile.json'
        self.config = Path(self.temp.name) / 'telegram/config.json'
        self.old_umask = os.umask(0o077)
        self.addCleanup(os.umask, self.old_umask)
        C.write_private(self.profile, C.DEFAULT_PROFILE)
        C.write_private(self.config, {'version': 1, 'chatId': -10, 'pairedAt': 100, 'botToken': '123:' + 'synthetic_' * 4})
        self.candidate = {'id': 'a' * 20, 'name': 'Fixture engineering conference', 'url': URL,
                          'location': 'Spain', 'eventDates': [], 'discoverySource': C.FEED}
        self.verified = C.verify_primary(self.candidate, HTML, NOW)
        self.snapshot = {'observedAt': NOW.isoformat(), 'opportunities': [self.verified],
                         'profile': C.DEFAULT_PROFILE, 'sources': [], 'coverage': 'fixture'}
        self.answer = json.dumps({'recommendations': [{'id': 'a' * 20, 'reason': 'Encaja con las plataformas agénticas.', 'proposalTitle': 'Ingeniería de plataformas agénticas'}]})

    def test_primary_evidence_requires_future_deadline_and_submission(self):
        self.assertEqual('2026-12-13T22:59:00+00:00', self.verified['deadline'])
        self.assertIsNone(C.verify_primary(self.candidate, HTML, NOW + timedelta(days=3)))
        for html in [b'<p>CFP open until someday</p>', HTML.replace(b'Submit a session', b'Closed')]:
            with self.assertRaises(ValueError):
                C.verify_primary(self.candidate, html, NOW)

    def test_fixed_source_allowlist_and_no_private_or_arbitrary_urls(self):
        for url in ['http://sessionize.com/a', 'https://127.0.0.1/a', 'https://evil.invalid/a',
                    'https://sessionize.com:8443/a', 'https://' + 'user' + ':' + 'pass' + '@sessionize.com/a',
                    'https://sessionize.com/account/login']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                C.public_url(url)
        self.assertEqual(URL, C.canonical_cfp(URL + '?tracking=one'))
        self.assertIsNone(C.canonical_cfp('https://papercall.io/fixture'))

    def test_collector_deduplicates_and_only_keeps_primary_verified_matches(self):
        requests = []
        def get(url, limit=None):
            requests.append(url)
            if url == C.FEED:
                return json.dumps([{'untilDate': (NOW.timestamp() + 86400) * 1000, 'link': URL,
                                    'conf': {'name': 'Agentic software engineering', 'location': 'Spain'}}] * 2).encode()
            if url == URL:
                return HTML
            return b'[]'
        result = C.collect(C.DEFAULT_PROFILE, NOW, get)
        self.assertEqual(1, len(result['opportunities']))
        self.assertEqual(1, requests.count(URL))
        self.assertEqual(9, len(result['sources']))
        self.assertLess(len(json.dumps(result).encode()), 48000)

    def test_all_sources_unavailable_cannot_be_reported_as_no_results(self):
        def unavailable(url, limit=None):
            raise OSError('synthetic unavailable')
        with self.assertRaises(ValueError):
            C.collect(C.DEFAULT_PROFILE, NOW, unavailable)

    def test_all_primary_failures_cannot_be_successful_empty(self):
        def get(url, limit=None):
            if url == C.FEED:
                return json.dumps([{'untilDate': (NOW.timestamp() + 86400) * 1000, 'link': URL,
                                    'conf': {'name': 'Engineering conference'}}]).encode()
            if url == URL:
                raise OSError('synthetic primary outage')
            return b'[]'
        with self.assertRaises(ValueError):
            C.collect(C.DEFAULT_PROFILE, NOW, get)

    def test_multilingual_snapshot_fits_actual_private_file_encoding(self):
        def get(url, limit=None):
            if url == C.FEED:
                return json.dumps([{'untilDate': (NOW.timestamp() + 86400) * 1000,
                                    'link': f'https://sessionize.com/fixture-{n}/',
                                    'conf': {'name': 'Engineering conference'}} for n in range(6)]).encode()
            if 'sessionize.com' in url:
                return HTML + ('漢' * 3800).encode()
            return b'[]'
        snapshot = C.collect(C.DEFAULT_PROFILE, NOW, get)
        C.write_private(self.root/'snapshot.json', snapshot)
        self.assertLessEqual((self.root/'snapshot.json').stat().st_size, 30000)
        self.assertGreater(len(snapshot['opportunities']), 0)
        known = {(row['id'], row['deadline']) for row in snapshot['opportunities']}
        second = C.collect(C.DEFAULT_PROFILE, NOW, get, known=known)
        self.assertFalse(any((row['id'], row['deadline']) in known for row in second['opportunities']))

    def test_html_entities_are_bounded_for_default_dotnet_wire_encoding(self):
        def get(url, limit=None):
            if url == C.FEED:
                return json.dumps([{'untilDate': (NOW.timestamp() + 86400) * 1000,
                                    'link': f'https://sessionize.com/fixture-{n}/',
                                    'conf': {'name': 'Engineering conference'}} for n in range(6)]).encode()
            if 'sessionize.com' in url:
                return HTML + b'&amp;' * 4000
            return b'[]'
        snapshot = C.collect(C.DEFAULT_PROFILE, NOW, get)
        self.assertLessEqual(C.wire_size(snapshot), 30000)
        self.assertLess(len(snapshot['opportunities']), 6)
        self.assertGreater(len(snapshot['opportunities']), 0)

    def test_model_only_selects_existing_ids_and_bounded_text(self):
        rows = C.recommendations(self.answer, self.snapshot)
        self.assertEqual(URL, rows[0]['url'])
        self.assertEqual(self.verified['deadline'], rows[0]['deadline'])
        for answer in [self.answer.replace('a' * 20, 'b' * 20),
                       json.dumps({'recommendations': [{'id': 'a' * 20, 'reason': 'x', 'proposalTitle': 'x', 'url': 'https://evil.invalid'}]}),
                       '{"recommendations":[],"command":"submit"}', 'not JSON']:
            with self.assertRaises(ValueError):
                C.recommendations(answer, self.snapshot)

    def test_minor_model_length_overrun_is_bounded_without_another_model_call(self):
        value=json.loads(self.answer)
        value['recommendations'][0]['reason']='Una explicación de encaje temático. ' * 9
        rows=C.recommendations(json.dumps(value), self.snapshot)
        self.assertLessEqual(len(rows[0]['reason']), 280)
        self.assertTrue(rows[0]['reason'].endswith('…'))
        value['recommendations'][0]['reason']='x' * 561
        with self.assertRaises(ValueError):
            C.recommendations(json.dumps(value), self.snapshot)

    def test_successful_retry_resolves_same_day_failure_alert(self):
        with C.private_state(self.root) as db:
            db.execute('INSERT INTO alerts(day) VALUES(?)', ('2026-12-12',))
        self.research()
        with C.private_state(self.root) as db:
            self.assertEqual('recovered',db.execute('SELECT delivered FROM alerts WHERE day=?',('2026-12-12',)).fetchone()[0])

    def research(self, current=NOW):
        with (patch.object(C, 'collect', return_value=self.snapshot),
              contextlib.redirect_stdout(io.StringIO())):
            C.research(self.root, self.profile, 'unused-in-fixture', current,
                       assess=lambda: {'answer': self.answer})

    def test_daily_run_deduplication_does_not_repeat_model_calls(self):
        self.research()
        with patch.object(C, 'collect', side_effect=AssertionError('duplicate research')):
            C.research(self.root, self.profile, 'unused-in-fixture', NOW)
        self.research(NOW + timedelta(days=1))
        with C.private_state(self.root) as db:
            self.assertEqual(1, db.execute('SELECT count(*) FROM notices').fetchone()[0])
            self.assertEqual(2, db.execute('SELECT count(*) FROM runs').fetchone()[0])

    def test_dismissal_survives_future_research(self):
        self.research()
        with C.private_state(self.root) as db:
            db.execute('INSERT INTO dismissals VALUES(?)', ('a' * 20,))
        self.research(NOW + timedelta(days=1))
        with patch.object(C, 'send') as send:
            C.notify(self.root, self.config, NOW, client=object())
        send.assert_not_called()

    def test_quiet_hours_make_no_telegram_or_primary_requests(self):
        self.research()
        with patch.object(C, 'fetch', side_effect=AssertionError('night network')), patch.object(C, 'send') as send:
            C.notify(self.root, self.config, NOW.replace(hour=2), client=object())
        send.assert_not_called()

    def test_successful_delivery_revalidates_and_deduplicates(self):
        self.research()
        with patch.object(C, 'fetch', return_value=HTML), patch.object(C, 'send', return_value=42) as send:
            C.notify(self.root, self.config, NOW, client=object())
            C.notify(self.root, self.config, NOW, client=object())
        self.assertEqual(1, send.call_count)
        message = send.call_args.args[2]
        self.assertIn(URL, message)
        self.assertIn('Europe/Madrid', message)
        self.assertIn('Encaje sugerido', message)

    def test_delivery_failure_keeps_notice_pending_and_closed_cfp_cannot_send(self):
        self.research()
        with patch.object(C, 'fetch', return_value=HTML), patch.object(C, 'send', side_effect=C.NotificationError('fixture')):
            with self.assertRaises(C.NotificationError):
                C.notify(self.root, self.config, NOW, client=object())
        with C.private_state(self.root) as db:
            self.assertEqual(1, db.execute('SELECT count(*) FROM notices WHERE delivered IS NULL').fetchone()[0])
        with patch.object(C, 'fetch', return_value=HTML), patch.object(C, 'send') as send:
            C.notify(self.root, self.config, NOW + timedelta(days=3), client=object())
        send.assert_not_called()

    def test_broken_primary_does_not_block_another_notice(self):
        self.research()
        second = dict(self.verified, id='b' * 20, url='https://sessionize.com/second-fixture/',
                      reason='Otro encaje', proposalTitle='Otra charla')
        with C.private_state(self.root) as db:
            db.execute('INSERT INTO notices(id,deadline,payload) VALUES(?,?,?)',
                       (second['id'], second['deadline'], json.dumps(second)))
        def get(url, limit=None):
            if url == URL:
                raise OSError('synthetic primary unavailable')
            return HTML
        with patch.object(C, 'fetch', side_effect=get), patch.object(C, 'send', return_value=42) as send:
            C.notify(self.root, self.config, NOW, client=object())
            C.notify(self.root, self.config, NOW, client=object())
        self.assertEqual(1, send.call_count)
        self.assertIn(second['url'], send.call_args.args[2])
        with C.private_state(self.root) as db:
            self.assertIsNotNone(db.execute('SELECT retryAt FROM notices WHERE id=?', ('a' * 20,)).fetchone()[0])

    def test_failure_alert_is_daytime_and_sent_once(self):
        with C.private_state(self.root) as db:
            db.execute('INSERT INTO alerts(day) VALUES(?)', ('2026-12-12',))
        with patch.object(C, 'send', return_value=42) as send:
            C.notify(self.root, self.config, NOW, client=object())
            C.notify(self.root, self.config, NOW, client=object())
        self.assertEqual(1, send.call_count)
        self.assertIn('no pudo completarse', send.call_args.args[2])


if __name__ == '__main__':
    unittest.main()
