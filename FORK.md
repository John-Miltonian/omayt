# Local development fork

Upstream: https://github.com/sabb4th/omayt
Fork: https://github.com/John-Miltonian/omayt

Current changes:
- Normal startup does not edit global yt-dlp or mpv configuration. Explicit repair actions still can.
- yt-dlp uses Chrome browser cookies for searches, playback and downloads.
- Set `OMAYT_BROWSER=none` to disable browser cookies.

Chrome cookie decryption has not succeeded on the development laptop yet.
Account authentication is unverified. Subscriptions support is not implemented.

Development source: `~/Work/omayt/omayt`.
Installed executable: `~/.local/bin/omayt` (a copy; reinstall after edits).
Do not run upstream `install.sh`: it overwrites ytfzf configuration.

Next work: resolve Chrome keyring access, then add a subscriptions feed with clear authentication errors.
