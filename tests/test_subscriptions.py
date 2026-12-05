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
    def setUp(self):
        for p in Path(scratch.name).rglob('*.json'):
            p.unlink()

    @staticmethod
    def fzf_action(action, vid='abcdefghijk', query=''):
        return subprocess.CompletedProcess([], 0, f'{query}\n{action}\n{vid}\tTest\n', '')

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

    def test_for_you_menu_cli_and_authenticated_endpoint(self):
        with patch.object(app, '_list_downloaded_files', return_value=[]):
            items = app.OmarchyMainMenu()._build_menu_items()
        self.assertTrue(any(i.get('id') == 'for_you' and i.get('key') == '9' for i in items))
        with patch.object(app, 'run_tui', return_value=0) as run:
            app.main(['--for-you'])
            run.assert_called_once_with(start_in_for_you=True)
        response = subprocess.CompletedProcess([], 0, '{"entries": [{"id":"abcdefghijk"}]}', '')
        with patch.object(app.subprocess, 'run', return_value=response) as run:
            self.assertEqual(len(app.fetch_for_you(60)), 1)
            args = run.call_args.args[0]
            self.assertEqual(args[-1], 'https://www.youtube.com/')
            self.assertIn('--cookies-from-browser', args)
            self.assertEqual(args[args.index('--playlist-end') + 1], '60')

    def test_switch_between_account_feeds_and_resume_for_you(self):
        video = app._subscription_rows({'entries': [{'id': 'abcdefghijk', 'title': 'Test'}]})
        actions = [self.fzf_action(key) for key in ('subscriptions', 'for_you', 'refresh')]
        actions.append(subprocess.CompletedProcess([], 130, '', ''))
        with patch.object(app, 'fetch_for_you', return_value=video) as home, \
             patch.object(app, 'fetch_subscriptions', return_value=video) as subs, \
             patch.object(app.subprocess, 'run', side_effect=actions) as run, \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui(start_in_for_you=True)
            self.assertEqual(home.call_count, 3)
            subs.assert_called_once_with(30)
            self.assertEqual(app.load_json_file(app.STATE_FILE, {})['mode'], 'for_you')
            self.assertIn('--bind=ctrl-y:print(for_you)+accept', run.call_args.args[0])
        with patch.object(app.subprocess, 'run', return_value=subprocess.CompletedProcess([], 130, '', '')) as run, \
             patch.object(app, 'fetch_for_you') as home, \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui()
            home.assert_not_called()
            self.assertTrue(any('For You (1)' in arg for arg in run.call_args.args[0]))

    def test_browser_refresh_load_more_and_playback(self):
        videos = app._subscription_rows({'entries': [
            {'id': f'{i:011d}', 'title': f'Test {i}'} for i in range(30)]})
        vid = videos[0]['id']
        actions = [self.fzf_action(key, vid) for key in ('more', 'refresh', 'alt-a')]
        actions.append(subprocess.CompletedProcess([], 130, '', ''))
        with patch.object(app, 'fetch_subscriptions', return_value=videos) as fetch, \
             patch.object(app.subprocess, 'run', side_effect=actions) as run, \
             patch.object(app, 'prefetch_thumbnails_async'), \
             patch.object(app, 'play_video') as play:
            self.assertEqual(app.run_subscriptions_tui(), 0)
            self.assertEqual([c.args[0] for c in fetch.call_args_list], [30, 60, 60])
            play.assert_called_once_with(vid, mode='audio')
            command = run.call_args_list[0].args[0]
            self.assertIn('--bind=ctrl-u:print(subscriptions)+accept', command)
            self.assertIn('--bind=ctrl-r:print(refresh)+accept', command)
            self.assertTrue(any('Subscriptions (30)' in c for c in command))
            self.assertIn('__MORE__', run.call_args_list[0].kwargs['input'])

    def test_resume_preserves_subscriptions_source(self):
        video = app._subscription_rows({'entries': [{'id': 'abcdefghijk', 'title': 'Test'}]})
        app.save_json_file(app.LAST_LIST_FILE, video)
        app.save_json_file(app.SUBSCRIPTIONS_FILE, video)
        app.save_json_file(app.STATE_FILE, {'mode': 'subscriptions', 'limit': 60, 'has_more': True})
        with patch.object(app.subprocess, 'run', return_value=subprocess.CompletedProcess([], 130, '', '')) as run, \
             patch.object(app, 'fetch_subscriptions') as fetch, \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui()
            fetch.assert_not_called()
            self.assertTrue(any('Subscriptions (1)' in c for c in run.call_args.args[0]))
            self.assertIn('__MORE__', run.call_args.kwargs['input'])

    def test_failed_refresh_preserves_feed_and_resume_state(self):
        video = app._subscription_rows({'entries': [{'id': 'abcdefghijk', 'title': 'Test'}]})
        actions = [self.fzf_action('refresh'), subprocess.CompletedProcess([], 130, '', '')]
        with patch.object(app, 'fetch_subscriptions', side_effect=[video, app.SubscriptionsError('Session expired')]), \
             patch.object(app.subprocess, 'run', side_effect=actions) as run, \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui(start_in_subscriptions=True)
            self.assertIn('Session expired', run.call_args.kwargs['input'])
            self.assertIn('abcdefghijk', run.call_args.kwargs['input'])
            self.assertEqual(app.load_json_file(app.STATE_FILE, {})['mode'], 'subscriptions')

    def test_switch_subscriptions_to_history_and_back(self):
        video = app._subscription_rows({'entries': [{'id': 'abcdefghijk', 'title': 'Test'}]})
        actions = [self.fzf_action(key) for key in ('history', 'subscriptions')]
        actions.append(subprocess.CompletedProcess([], 130, '', ''))
        with patch.object(app, 'fetch_subscriptions', return_value=video) as fetch, \
             patch.object(app.subprocess, 'run', side_effect=actions), \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui(start_in_subscriptions=True)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(app.load_json_file(app.STATE_FILE, {})['mode'], 'subscriptions')

    def test_subscriptions_filter_uses_loaded_feed(self):
        video = app._subscription_rows({'entries': [
            {'id': 'abcdefghijk', 'title': 'Short', 'duration': 60},
            {'id': '01234567890', 'title': 'Long', 'duration': 3600}]})
        actions = [self.fzf_action('filter'), subprocess.CompletedProcess([], 130, '', '')]
        with patch.object(app, 'fetch_subscriptions', return_value=video) as fetch, \
             patch.object(app.subprocess, 'run', side_effect=actions) as run, \
             patch.object(app, 'choose_search_filter_tui', return_value='short'), \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui(start_in_subscriptions=True)
            fetch.assert_called_once()
            self.assertIn('abcdefghijk', run.call_args.kwargs['input'])
            self.assertNotIn('01234567890', run.call_args.kwargs['input'])
            self.assertEqual(app.load_json_file(app.STATE_FILE, {})['filter'], 'short')

    def test_empty_filtered_feed_resumes_without_falling_back_to_history(self):
        app.save_json_file(app.STATE_FILE, {'mode': 'subscriptions', 'filter': 'short', 'limit': 30, 'has_more': True})
        app.save_json_file(app.LAST_LIST_FILE, [])
        app.save_json_file(app.SUBSCRIPTIONS_FILE, [])
        app.save_json_file(app.HISTORY_FILE, [{'id': 'abcdefghijk', 'title': 'History item'}])
        with patch.object(app.subprocess, 'run', return_value=subprocess.CompletedProcess([], 130, '', '')) as run, \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui()
            self.assertTrue(any('Subscriptions (0)' in c for c in run.call_args.args[0]))
            self.assertNotIn('History item', run.call_args.kwargs['input'])

    def test_search_leaves_subscriptions_mode(self):
        video = app._subscription_rows({'entries': [{'id': 'abcdefghijk', 'title': 'Test'}]})
        actions = [self.fzf_action('search', query='new search'), subprocess.CompletedProcess([], 130, '', '')]
        with patch.object(app, 'fetch_subscriptions', return_value=video), \
             patch.object(app.subprocess, 'run', side_effect=actions) as run, \
             patch.object(app, 'search_youtube', return_value=video) as search, \
             patch.object(app, 'prefetch_thumbnails_async'), \
             patch.object(app.os, 'system'):
            app.run_tui(start_in_subscriptions=True)
            search.assert_called_once_with('new search', max_results=30, search_filter='all')
            command = run.call_args.args[0]
            self.assertTrue(any('Search: new search' in c for c in command))
            self.assertFalse(any('Subscriptions (1)' in c for c in command))

    def test_shared_fzf_options_are_accepted_by_installed_fzf(self):
        video = app._subscription_rows({'entries': [{'id': 'abcdefghijk', 'title': 'Test'}]})
        real_run = subprocess.run
        def validate(args, **kwargs):
            result = real_run([*args, '--filter=Test'], **kwargs, stderr=subprocess.PIPE)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('abcdefghijk', result.stdout)
            return subprocess.CompletedProcess([], 130, '', '')
        with patch.object(app, 'fetch_subscriptions', return_value=video), \
             patch.object(app.subprocess, 'run', side_effect=validate), \
             patch.object(app, 'prefetch_thumbnails_async'):
            app.run_tui(start_in_subscriptions=True)


if __name__ == '__main__':
    unittest.main()
