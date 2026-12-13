"""Send-only boundary checks; no real Telegram or model requests."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

SPEC = importlib.util.spec_from_file_location(
    'telegram_notifications', Path(__file__).resolve().parents[1] / 'run/telegram_notifications.py')
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)
TOKEN = '123:' + 'synthetic_' * 4


class SenderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config_path = self.root / 'config/config.json'
        self.state = self.root / 'state/delivery.json'
        self.report = self.root / 'report.json'
        self.config = {'version': 1, 'chatId': -10, 'pairedAt': 100, 'botToken': TOKEN}
        self.client = M.Telegram(TOKEN)
        self.sent = []

        def call(method, **arguments):
            if method == 'getChat':
                return {'id': arguments['chat_id'], 'type': 'group'}
            self.assertEqual('sendMessage', method)
            self.sent.append(arguments)
            return {'message_id': len(self.sent), 'chat': {'id': arguments['chat_id']}}
        self.client.call = call

    def assessment(self, answer='Synthetic healthy observation.', timestamp=200):
        self.report.write_text(json.dumps({'answer': answer}))
        os.utime(self.report, (timestamp, timestamp))

    def deliver(self):
        with contextlib.redirect_stdout(io.StringIO()):
            M.deliver_assessment(self.config, self.client, self.report, self.state)

    def test_scoped_plain_text_delivery_deduplicates_but_new_reports_send(self):
        self.assessment('<b>Observation</b> [link](https://example.invalid)')
        self.deliver()
        self.deliver()
        self.assertEqual(1, len(self.sent))
        self.assertEqual(-10, self.sent[0]['chat_id'])
        self.assertNotIn('parse_mode', self.sent[0])
        self.assertIn('<b>Observation</b>', self.sent[0]['text'])
        self.assertTrue(self.sent[0]['link_preview_options']['is_disabled'])
        self.assertEqual(0o600, self.state.stat().st_mode & 0o777)
        self.assertEqual(0o700, self.state.parent.stat().st_mode & 0o777)
        self.assessment(timestamp=300)
        self.deliver()
        self.assertEqual(2, len(self.sent))

    def test_absent_and_pre_pairing_reports_are_skipped(self):
        self.deliver()
        self.assessment(timestamp=99)
        self.deliver()
        self.assertEqual([], self.sent)

    def test_failed_delivery_can_retry(self):
        self.assessment()
        with patch.object(self.client, 'call', side_effect=M.NotificationError('Synthetic failure')):
            with self.assertRaises(M.NotificationError):
                self.deliver()
        self.assertFalse(self.state.exists())
        self.deliver()
        self.assertEqual(1, len(self.sent))

    def test_invalid_answers_do_not_send(self):
        for answer in [None, '', 123, [], {'command': 'repair'}]:
            self.assessment(answer)
            with self.assertRaises(M.NotificationError):
                self.deliver()
        self.assertEqual([], self.sent)

    def test_unicode_answer_fits_one_message(self):
        self.assessment('🐾' * 5000)
        self.deliver()
        self.assertLessEqual(len(self.sent[0]['text'].encode('utf-16-le')) // 2, 4096)

    def test_private_configuration_roundtrip_and_shared_file_denial(self):
        M.write_private(self.config_path, self.config)
        self.assertEqual(self.config, M.read_config(self.config_path))
        self.config_path.chmod(0o644)
        with self.assertRaises(M.NotificationError):
            M.read_config(self.config_path)

    def test_symlink_and_shared_directory_are_denied(self):
        M.write_private(self.config_path, self.config)
        link = self.root / 'link'
        link.symlink_to(self.config_path)
        with self.assertRaises(M.NotificationError):
            M.read_config(link)
        self.config_path.parent.chmod(0o755)
        with self.assertRaises(M.NotificationError):
            M.write_private(self.config_path, self.config)
        self.assertEqual(0o755, self.config_path.parent.stat().st_mode & 0o777)

    def test_invalid_target_is_denied(self):
        for target in [123, 'group-name', True, None]:
            M.write_private(self.config_path, dict(self.config, chatId=target))
            with self.assertRaises(M.NotificationError):
                M.read_config(self.config_path)

    def test_http_errors_do_not_expose_bot_token(self):
        client = M.Telegram(TOKEN)
        error = urllib.error.HTTPError('https://api.telegram.org/bot' + TOKEN + '/sendMessage',
                                       401, 'Synthetic response ' + TOKEN, {}, None)
        with patch.object(client.opener, 'open', side_effect=error):
            with self.assertRaises(M.NotificationError) as raised:
                client.call('sendMessage')
        self.assertNotIn(TOKEN, str(raised.exception))
        self.assertIn('401', str(raised.exception))

    def test_redirect_is_denied(self):
        with self.assertRaises(M.NotificationError):
            M.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.invalid')

    def test_wrong_group_confirmation_is_not_recorded(self):
        self.assessment()
        def call(method, **arguments):
            if method == 'getChat':
                return {'id': -10, 'type': 'group'}
            return {'message_id': 1, 'chat': {'id': -11}}
        with patch.object(self.client, 'call', side_effect=call):
            with self.assertRaises(M.NotificationError):
                self.deliver()
        self.assertFalse(self.state.exists())

    def test_group_becoming_public_or_wrong_destination_cannot_receive_reports(self):
        self.assessment()
        for chat in [{'id': -10, 'type': 'supergroup', 'username': 'now_public'},
                     {'id': -10, 'type': 'supergroup', 'active_usernames': ['public_alias']},
                     {'id': -11, 'type': 'group'}, {'id': -10, 'type': 'channel'}]:
            with self.subTest(chat=chat):
                with patch.object(self.client, 'call', return_value=chat) as call:
                    with self.assertRaises(M.NotificationError):
                        self.deliver()
                call.assert_called_once_with('getChat', chat_id=-10)
                self.assertFalse(self.state.exists())


class PairingTests(unittest.TestCase):
    def update(self, **changes):
        message = {'date': 200, 'text': '/herd_pair@fixture_bot nonce',
                   'chat': {'id': -10, 'type': 'group'}, 'from': {'id': 42, 'is_bot': False}}
        message.update(changes)
        return {'update_id': 1, 'message': message}

    def test_fresh_private_human_command_required(self):
        command = '/herd_pair@fixture_bot nonce'
        self.assertEqual(({'id': -10, 'type': 'group'}, 42), M.matching_group(self.update(), command, 100))
        for changes in [{'date': 99}, {'text': '/herd_pair@fixture_bot wrong'},
                        {'forward_origin': {'type': 'user'}}, {'sender_chat': {'id': -20}},
                        {'from': {'id': 42, 'is_bot': True}}, {'from': {}},
                        {'chat': {'id': -10, 'type': 'supergroup', 'username': 'public_group'}},
                        {'chat': {'id': 42, 'type': 'private'}},
                        {'chat': {'id': -10, 'type': 'channel'}}]:
            with self.subTest(changes=changes):
                self.assertIsNone(M.matching_group(self.update(**changes), command, 100))

    def test_pairing_validates_membership_and_exits_after_one_test(self):
        calls = []

        def call(_client, method, **arguments):
            calls.append(method)
            return {'getMe': {'id': 7, 'username': 'fixture_bot', 'is_bot': True},
                    'getWebhookInfo': {'url': ''}, 'getUpdates': [self.update()],
                    'getChat': {'id': -10, 'type': 'group'}, 'getChatMember': {'status': 'member'},
                    'sendMessage': {'message_id': 99, 'chat': {'id': -10}}}[method]

        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / 'private/config.json'
            with (patch.object(M.Telegram, 'call', call),
                  patch.object(M.secrets, 'token_urlsafe', return_value='nonce'),
                  patch.object(M.time, 'time', return_value=200),
                  contextlib.redirect_stdout(io.StringIO())):
                M.pair(config, TOKEN)
            value = M.read_config(config)
            self.assertEqual(-10, value['chatId'])
            self.assertEqual(42, value['pairedBy'])
            self.assertEqual(1, calls.count('sendMessage'))
            self.assertEqual(1, calls.count('getUpdates'))

    def test_existing_webhook_and_disabled_privacy_are_denied(self):
        for privacy, webhook in [(True, ''), (False, 'https://example.invalid')]:
            def call(_client, method, **arguments):
                return {'getMe': {'id': 7, 'username': 'fixture_bot', 'is_bot': True,
                                  'can_read_all_group_messages': privacy},
                        'getWebhookInfo': {'url': webhook}}[method]
            with tempfile.TemporaryDirectory() as directory:
                config = Path(directory) / 'config.json'
                with patch.object(M.Telegram, 'call', call):
                    with self.assertRaises(M.NotificationError):
                        M.pair(config, TOKEN)
                self.assertFalse(config.exists())


if __name__ == '__main__':
    unittest.main()
