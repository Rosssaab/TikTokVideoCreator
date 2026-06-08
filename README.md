# PocketLawyer-TikTok

Single workspace: **DesktopVideoApp** (screenshots + text + Azure TTS → MP4) plus a light posting pipeline.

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

Azure TTS: `python setup_azure_tts.py` (or keep existing `app_settings.json`).

## Layout

| Path | Purpose |
|------|---------|
| `main.py`, `video_*.py`, … | Video editor (from DesktopVideoApp) |
| `drafts/` | Saved slide projects |
| `sources/screenshots/` | Drop raw screenshots here |
| `outbox/ready/` | Finished MP4s — review before upload |
| `outbox/posted/` | Archive after social upload |
| `output/` | Temp WAV/audio while rendering |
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
