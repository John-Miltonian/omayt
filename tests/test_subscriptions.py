import importlib.machinery
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

# Import with isolated writable directories; never touch the user's profile.
scratch = tempfile.TemporaryDirectory()
with patch.dict(os.environ, {'XDG_CONFIG_HOME': scratch.name + '/config',
                             'XDG_CACHE_HOME': scratch.name + '/cache'}):
    loader = importlib.machinery.SourceFileLoader('omayt', str(Path(__file__).resolve().parents[1] / 'omayt'))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    app = importlib.util.module_from_spec(spec)
    loader.exec_module(app)


class SubscriptionsTests(unittest.TestCase):
    def test_cookie_options_match_cli(self):
        from yt_dlp import parse_options
        with patch.dict(os.environ, {'OMAYT_BROWSER': 'chrome', 'OMAYT_KEYRING': 'gnomekeyring'}):
            parsed = parse_options(app._browser_cookie_args()).ydl_opts
            self.assertEqual(parsed['cookiesfrombrowser'], app._browser_cookie_options()['cookiesfrombrowser'])
        with patch.dict(os.environ, {'OMAYT_BROWSER': 'none'}):
            self.assertEqual(app._browser_cookie_args(), [])
            self.assertEqual(app._browser_cookie_options(), {})

    def test_normalizes_deduplicates_and_sanitizes_feed(self):
        rows = app._subscription_rows({'entries': [
            None, {'id': 'channel'},
            {'id': 'abcdefghijk', 'title': 'hello\n\x1bworld', 'channel': 'author\tname'},
            {'id': 'abcdefghijk', 'title': 'duplicate'},
        ]})
        self.assertEqual(len(rows), 1)
        self.assertNotIn('\x1b', rows[0]['title'])
        self.assertNotIn('\t', rows[0]['channel'])
        self.assertEqual(rows[0]['url'], 'https://www.youtube.com/watch?v=abcdefghijk')

    def test_auth_disabled_does_not_launch_process(self):
        with patch.dict(os.environ, {'OMAYT_BROWSER': 'none'}), patch.object(app.subprocess, 'run') as run:
            with self.assertRaisesRegex(app.SubscriptionsError, 'require browser cookies'):
                app.fetch_subscriptions()
            run.assert_not_called()

    def test_decryption_warning_cannot_look_like_empty_feed(self):
        response = subprocess.CompletedProcess([], 0, '{"entries": []}', 'cannot decrypt v11 cookies')
        with patch.dict(os.environ, {'OMAYT_BROWSER': 'chrome'}), patch.object(app.subprocess, 'run', return_value=response):
            with self.assertRaisesRegex(app.SubscriptionsError, 'could not be decrypted'):
                app.fetch_subscriptions()

    def test_login_timeout_and_invalid_responses(self):
        for response, expected in [
            (subprocess.CompletedProcess([], 1, '', 'Sign in required'), 'did not accept'),
            (subprocess.CompletedProcess([], 0, '{}', ''), 'invalid subscriptions'),
        ]:
            with self.subTest(expected=expected), patch.object(app.subprocess, 'run', return_value=response):
                with self.assertRaisesRegex(app.SubscriptionsError, expected):
                    app.fetch_subscriptions()
        with patch.object(app.subprocess, 'run', side_effect=subprocess.TimeoutExpired([], 90)):
            with self.assertRaisesRegex(app.SubscriptionsError, '90 seconds'):
                app.fetch_subscriptions()

    def test_feed_limit_and_database_without_search_state_changes(self):
        response = subprocess.CompletedProcess([], 0, '{"entries": [{"id":"abcdefghijk","title":"Test"}]}', '')
        with patch.object(app.subprocess, 'run', return_value=response) as run, patch.object(app, 'save_json_file') as save:
            self.assertEqual(len(app.fetch_subscriptions(60)), 1)
            cmd = run.call_args.args[0]
            self.assertEqual(cmd[cmd.index('--playlist-end') + 1], '60')
            self.assertEqual(cmd[-1], 'https://www.youtube.com/feed/subscriptions')
            self.assertEqual(save.call_args.args[0], app.VIDEOS_DB_FILE)

    def test_menu_and_cli_route_to_subscriptions(self):
        with patch.object(app, '_list_downloaded_files', return_value=[]):
            items = app.OmarchyMainMenu()._build_menu_items()
        self.assertTrue(any(i.get('id') == 'subscriptions' and i.get('key') == '8' for i in items))
        with patch.object(app, 'run_subscriptions_tui', return_value=0) as run:
            self.assertEqual(app.main(['--subscriptions']), 0)
            run.assert_called_once()

    def test_browser_refresh_load_more_and_playback(self):
        video = app._subscription_rows({'entries': [{'id': 'abcdefghijk', 'title': 'Test'}]})
        actions = [subprocess.CompletedProcess([], 0, key + '\nabcdefghijk\tTest\n', '')
                   for key in ('alt-m', 'ctrl-r', 'alt-a')]
        actions.append(subprocess.CompletedProcess([], 130, '', ''))
        with patch.object(app, 'fetch_subscriptions', return_value=video) as fetch, \
             patch.object(app.subprocess, 'run', side_effect=actions), \
             patch.object(app, 'prefetch_thumbnails_async'), \
             patch.object(app, 'play_video') as play:
            self.assertEqual(app.run_subscriptions_tui(), 0)
            self.assertEqual([c.args[0] for c in fetch.call_args_list], [30, 60, 60])
            play.assert_called_once_with('abcdefghijk', mode='audio')


if __name__ == '__main__':
    unittest.main()
