# TikTokVideoCreator

Single workspace: screenshots + captions + **your own voice recordings** (no text-to-speech) → MP4, plus a light posting pipeline. Speech-to-text fills captions from recordings.

## Run the video app

```powershell
pip install -r requirements.txt
.\Run-Video-App.ps1
```

PowerShell needs `.\` for local scripts. Alternatives:

```powershell
.\Run-Video-App.bat
python main.py
```

## Layout

| Path | Purpose |
|------|---------|
| `main.py`, `video_*.py`, … | Video editor (from DesktopVideoApp) |
| Draft bundles (user-chosen folder) | Saved slide projects, images, and recordings |
| `sources/screenshots/` | Drop raw screenshots here |
| `outbox/ready/` | Finished MP4s — review before upload |
| `outbox/posted/` | Archive after social upload |
| `tools/` | `validate_manifest.py`, `archive_posted.py` |
| `manifests/` | Example TikTok sidecar JSON |
| `PROJECT-BRIEF.md` | Full workflow notes |

## Settings (in-app)

- **Format:** TikTok Portrait (9:16)
- **Output folder:** `outbox\ready` (set in `app_settings.json`)

## Pipeline commands

```bat
python tools\validate_manifest.py manifests\example.json --no-video-check
python tools\archive_posted.py pl-your-video-id
```

Not connected to PocketLawyer.life production DB or live APIs.
