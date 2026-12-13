"""Dolphin's source trust, edition retention and exact-channel delivery contracts."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'run'))
import dolphin as D

NOW = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
SOURCE = D.SOURCES[0][0]
URL = 'https://arxiv.org/abs/2612.12345'
RSS = b'''<rss><channel><item><title>Multi-agent software engineering</title><link>http://arxiv.org/abs/2612.12345v2</link><pubDate>Sat, 12 Dec 2026 10:00:00 GMT</pubDate><description>Studies agent coordination for software development and evaluation.</description></item></channel></rss>'''


class Client:
    def __init__(self):
        self.calls = []
        self.chat_id = -100123
        self.can_post = True
        self.fail_send = False
        self.wrong_ack = False

    def call(self, method, **args):
        self.calls.append((method, args))
        if method == 'getMe':
            return {'id': 42, 'username': 'herd_carmona_bot'}
        if method == 'getChat':
            return {'id': self.chat_id, 'username': D.CHANNEL, 'type': 'channel'}
        if method == 'getChatMember':
            return {'status': 'administrator', 'can_post_messages': self.can_post}
        if method == 'sendMessage':
            if self.fail_send:
                raise D.NotificationError('Synthetic lost acknowledgement.')
            return {'message_id': 7, 'chat': {'id': -999 if self.wrong_ack else self.chat_id}}
        raise AssertionError(method)


class DolphinTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'state'
        self.config = Path(self.tmp.name) / 'private/channel.json'
        self.umask = os.umask(0o077)
        self.addCleanup(os.umask, self.umask)
        self.article = D.parse_feed(RSS, SOURCE, 'paper', 'arXiv cs.MA', NOW)[0]
        self.answer = json.dumps({'items': [{'id': self.article['id'], 'title': 'Coordinación de agentes',
                                           'summary': 'Un estudio de coordinación para desarrollo de software.'}]})
        self.client = Client()
        D.bind_channel(self.config, client=self.client)

    def get(self, url):
        return RSS if url == SOURCE else b'<rss><channel/></rss>'

    def draft(self):
        return D.research(self.root, NOW, self.get, lambda: self.answer)['edition']

    def publish(self, identity, when=NOW):
        # Credential loading is tested through the same safe private reader as existing Telegram.
        with patch.object(D, 'channel_client', return_value=(D.read_private(self.config), self.client)):
            return D.publish(self.root, self.config, identity, when, self.client)

    def test_primary_link_canonicalization_deduplicates_arxiv_versions(self):
        self.assertEqual(URL, self.article['url'])
        self.assertEqual(D.public_link(URL + 'v5', SOURCE), URL)
        for url in ['https://127.0.0.1/abs/2612.12345', 'https://arxiv.org:444/abs/2612.12345',
                    'https://arxiv.org/account', 'https://evil.invalid/abs/2612.12345']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                D.public_link(url, SOURCE)

    def test_feed_dates_require_recent_known_timezone(self):
        self.assertEqual([], D.parse_feed(RSS, SOURCE, 'paper', 'arXiv', NOW + timedelta(days=8)))
        self.assertEqual([], D.parse_feed(RSS, SOURCE, 'paper', 'arXiv', NOW - timedelta(days=2)))
        with self.assertRaises(ValueError):
            D.timestamp('2026-12-12T10:00:00')

    def test_atom_releases_preserve_publisher_scope(self):
        source = D.SOURCES[3][0]
        atom = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Agent framework release</title><link href="https://github.com/microsoft/agent-framework/releases/tag/v1"/><updated>2026-12-12T10:00:00Z</updated><content>Agent orchestration improvements.</content></entry></feed>'''
        self.assertEqual(1, len(D.parse_feed(atom, source, 'release', 'Microsoft', NOW)))
        self.assertEqual([], D.parse_feed(atom.replace(b'microsoft/agent-framework/releases/tag', b'other/repo/releases/tag'), source, 'release', 'Microsoft', NOW))

    def test_xml_entity_and_unknown_feeds_fail_closed(self):
        for raw in [b'<!DOCTYPE rss><rss/>', b'<other/>', b'<!ENTITY malicious "x"><rss/>']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                D.parse_feed(raw, SOURCE, 'paper', 'arXiv', NOW)
        with self.assertRaises(ValueError):
            D.fetch('https://localhost/secret')

    def test_total_outage_is_distinct_from_empty_success(self):
        def fail(url):
            raise OSError('synthetic unavailable')
        with self.assertRaises(ValueError):
            D.collect(NOW, get=fail)
        empty = D.research(self.root, NOW, lambda _: b'<rss><channel/></rss>',
                           lambda: self.fail('empty research must not call model'))
        self.assertEqual(0, empty['selected'])
        self.assertNotIn('edition', empty)

    def test_partial_sources_are_disclosed(self):
        def get(url):
            if url != SOURCE:
                raise OSError('source unavailable')
            return RSS
        receipt = D.research(self.root, NOW, get, lambda: self.answer)
        with D.state(self.root) as db:
            payload = json.loads(db.execute('SELECT payload FROM editions').fetchone()[0])
        self.assertIn('Cobertura parcial', D.render(payload))
        self.assertEqual(1, receipt['selected'])

    def test_model_cannot_invent_ids_links_or_extra_fields(self):
        snapshot = {'articles': [self.article]}
        for row in [{'id': 'unknown', 'title': 'x', 'summary': 'x'},
                    {'id': self.article['id'], 'title': 'x', 'summary': 'https://evil.invalid/'},
                    {'id': self.article['id'], 'title': 'x', 'summary': 'x', 'url': 'x'},
                    {'id': self.article['id'], 'title': 'x' * 181, 'summary': 'x'}]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                D.selections(json.dumps({'items': [row]}), snapshot)
        value = json.loads(self.answer)
        value['items'] *= 2
        with self.assertRaises(ValueError):
            D.selections(json.dumps(value), snapshot)

    def test_research_is_draft_only_and_reserves_candidates(self):
        self.draft()
        self.assertFalse(any(c[0] == 'sendMessage' for c in self.client.calls))
        again = D.research(self.root, NOW, self.get, lambda: self.fail('reserved candidate must not reach model'))
        self.assertEqual(0, again['candidates'])

    def test_binding_does_not_duplicate_token_or_send(self):
        config = D.read_private(self.config)
        self.assertNotIn('botToken', config)
        self.assertEqual(0o600, self.config.stat().st_mode & 0o777)
        self.assertFalse(any(c[0] == 'sendMessage' for c in self.client.calls))
        with self.assertRaises(ValueError):
            D.bind_channel(self.config, client=self.client)

    def test_exact_channel_permission_and_id_checked_before_send(self):
        identity = self.draft()
        self.client.can_post = False
        with self.assertRaises(ValueError):
            self.publish(identity)
        self.client.can_post = True
        self.client.chat_id = -999
        with self.assertRaises(ValueError):
            self.publish(identity)
        self.assertFalse(any(c[0] == 'sendMessage' for c in self.client.calls))

    def test_successful_publish_deduplicates_and_keeps_source_link(self):
        identity = self.draft()
        self.assertEqual(7, self.publish(identity))
        self.assertEqual('already-published', self.publish(identity))
        sends = [c[1] for c in self.client.calls if c[0] == 'sendMessage']
        self.assertEqual(1, len(sends))
        self.assertIn(URL, sends[0]['text'])
        self.assertEqual(-100123, sends[0]['chat_id'])
        receipt = D.research(self.root, NOW, self.get, lambda: self.fail('published candidate must be excluded'))
        self.assertEqual(0, receipt['candidates'])

    def test_ambiguous_send_is_retained_and_never_automatically_retried(self):
        identity = self.draft()
        self.client.fail_send = True
        with self.assertRaises(D.NotificationError):
            self.publish(identity)
        self.client.fail_send = False
        with self.assertRaises(ValueError):
            self.publish(identity)
        self.assertEqual(1, sum(c[0] == 'sendMessage' for c in self.client.calls))
        with D.state(self.root) as db:
            self.assertEqual('uncertain', db.execute('SELECT status FROM editions').fetchone()[0])

    def test_wrong_ack_and_crash_intent_block_resend(self):
        identity = self.draft()
        self.client.wrong_ack = True
        with self.assertRaises(ValueError):
            self.publish(identity)
        with D.state(self.root) as db:
            db.execute("UPDATE editions SET status='sending'")
        with self.assertRaises(ValueError):
            self.publish(identity)

    def test_expired_draft_releases_candidates_for_a_fresh_edition(self):
        old = self.draft()
        receipt = D.research(self.root, NOW + timedelta(days=3), self.get, lambda: self.answer)
        fresh = receipt['edition']
        self.assertNotEqual(old, fresh)
        with D.state(self.root) as db:
            self.assertEqual('expired', db.execute('SELECT status FROM editions WHERE id=?', (old,)).fetchone()[0])
        with self.assertRaises(ValueError):
            self.publish(old, NOW + timedelta(days=3))
        self.assertEqual(7, self.publish(fresh, NOW + timedelta(days=3)))

    def test_stale_draft_is_not_published(self):
        with self.assertRaises(ValueError):
            self.publish(self.draft(), NOW + timedelta(days=3))
        self.assertFalse(any(c[0] == 'sendMessage' for c in self.client.calls))


if __name__ == '__main__':
    unittest.main()
