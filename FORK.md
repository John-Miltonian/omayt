# Local development fork

Upstream: https://github.com/sabb4th/omayt
Fork: https://github.com/John-Miltonian/omayt

Current changes:
- Normal startup does not edit global yt-dlp or mpv configuration. Explicit repair actions still can.
- yt-dlp uses Chrome browser cookies for searches, playback and downloads.
- Set `OMAYT_BROWSER=none` to disable browser cookies.

## For You

Run `omayt --for-you`, press **9** in the main menu, or **Ctrl-Y** in the explorer.
This loads personalized video recommendations from the signed-in YouTube Home
feed using yt-dlp's recommended-feed extractor. It shares the subscriptions
controls below, including Ctrl-R, Alt-M, filters and Resume Last Session.
YouTube controls the ordering; refetching may reorder recommendations. The TUI
shows extracted videos rather than all of the browser's shelves and other cards.
A live authenticated check retrieved five recommendations successfully.

## Subscriptions

Run `omayt --subscriptions`, or press **8** in the main menu.
This lists recent uploads from subscribed channels, rather than a list of channels.

- Enter plays video; Alt-A plays audio; Alt-D downloads; Alt-L copies the link.
- Use Ctrl-F, then type to filter the currently loaded videos.
- Ctrl-S searches YouTube; Ctrl-H switches to watch history.
- Ctrl-U opens subscriptions from the shared explorer.
- Ctrl-R refreshes subscriptions; Alt-M loads 30 more uploads; Esc returns.
- Alt-F applies the existing filters to loaded uploads; Ctrl-F toggles text filtering.
- Refresh/load more refetches the feed with a larger limit; feed order follows YouTube.
- Subscriptions uses the same explorer as search and history, including previews, players,
  download/clipboard actions, and Resume Last Session. Switching sources updates the
  current session; your search history and watch history are retained.

Chrome uses GNOME Keyring on this laptop. Install `python-secretstorage` through
pacman and unlock the desktop keyring. The fork explicitly selects gnomekeyring
for Chrome; override with `OMAYT_KEYRING` if Chrome uses another backend.
Cookie values are read by yt-dlp and are not exported to a cookie file.
Authentication errors are shown instead of silently returning an empty feed.

Verification: Chrome YouTube login cookies decrypt successfully. Unit tests cover
cookie option parity, feed normalization, auth failures, timeouts, menu/CLI routing,
refresh/load more, and playback dispatch. A live authenticated loader check retrieved five subscription videos successfully.
Interactive playback has not been manually verified.

Development source: `~/Work/omayt/omayt`.
Installed executable: `~/.local/bin/omayt` (a copy; reinstall after edits).
Do not run upstream `install.sh`: it overwrites ytfzf configuration.

Run checks with `python3 -m unittest discover -s tests -v`.
