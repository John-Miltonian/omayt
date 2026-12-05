# Local development fork

Upstream: https://github.com/sabb4th/omayt
Fork: https://github.com/John-Miltonian/omayt

Current changes:
- Normal startup does not edit global yt-dlp or mpv configuration. Explicit repair actions still can.
- yt-dlp uses Chrome browser cookies for searches, playback and downloads.
- Set `OMAYT_BROWSER=none` to disable browser cookies.

## Subscriptions

Run `omayt --subscriptions`, or press **8** in the main menu.
This lists recent uploads from subscribed channels, rather than a list of channels.

- Enter plays video; Alt-A plays audio; Alt-D downloads; Alt-L copies the link.
- Type to filter the currently loaded videos.
- Ctrl-R refreshes; Alt-M loads 30 more uploads; Esc returns.
- Refresh/load more refetches the feed with a larger limit; feed order follows YouTube.
- This feed does not replace the existing search/resume session.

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
