# Pocket Lawyer — TikTok Content Project Brief

**Use this document as the starting prompt for Cursor on your content PC.**

This is a **separate project** from [PocketLawyer.life](https://pocketlawyer.life). It does not run on the live web server, does not connect to production `sessions.db`, and does not share credentials with the main site.

---

## 1. Goal

Build a **local content pipeline** on a dedicated PC that:

1. Takes **screenshots + text** (via your existing video-creation form/app — not Flask).
2. Renders **9:16 vertical MP4s** suitable for TikTok.
3. Queues finished videos with **captions and hashtags** in sidecar files.
4. Supports **manual upload** first; optional **TikTok API upload** later.

The main Pocket Lawyer app stays on another machine/VPS. This project only receives **static marketing content** (tips, scenario titles, approved screenshots) — never user chat data.

---

## 2. Suggested project layout

Create a new folder, for example:

```
C:\PythonApps\TikTokVideoCreator\
```

Recommended structure:

```
TikTokVideoCreator/
├── README.md
├── .env.example
├── .gitignore
│
├── sources/                 # Raw inputs
│   ├── screenshots/         # PNG/JPG from site or mockups
│   ├── copy/                # Short scripts, hooks, captions (txt/md/json)
│   └── exports/             # Optional JSON dumps from main site (manual copy)
│
├── templates/               # Video layout presets (fonts, colours, safe zones)
│   └── default.json
│
├── workspace/               # Per-video working folders (your form may write here)
│   └── .gitkeep
│
├── outbox/
│   ├── ready/               # Rendered MP4 + manifest — review before upload
│   ├── posted/              # Archive after TikTok upload
│   └── failed/              # Renders or uploads that errored
│
├── manifests/               # One JSON per video (can mirror outbox/ready/)
│
├── logs/                    # Render + upload logs
│
├── your-video-app/          # Move or symlink your existing video form here
│   └── (your existing code)
│
└── tools/                   # Small scripts the pipeline uses
    ├── validate_manifest.py
    ├── move_to_ready.py
    └── (optional) tiktok_upload.py
```

Open **`C:\PythonApps\TikTokVideoCreator`** as the Cursor workspace root on the content PC.

---

## 3. Relationship to PocketLawyer.life

| Main site (other machine) | This project (content PC) |
|---------------------------|---------------------------|
| Flask app, Stripe, live DB | No Flask required |
| User sessions & chat | **Never** import chat logs |
| Production `.env` | Its own `.env` only |
| Deploy via git/VPS | Local run only |

**Content sources (allowed):**

- Screenshots of the public UI (home, chat, upgrade flow) from **local dev** or **staging**.
- Hand-written UK legal **information** snippets (not personalised advice).
- Scenario titles/themes from `scenario_catalog` — export manually as JSON if needed.
- Brand assets: logo, colours, pocketlawyer.life URL.

**Not allowed:**

- Real user messages, emails, license keys, IPs, visitor logs.
- Anything that looks like “we reviewed your case.”

**Standard on-screen / caption disclaimer** (adapt per video):

> General legal information for England & Wales — not legal advice. Always check official sources or a qualified adviser.

---

## 4. Video specifications (TikTok)

| Setting | Value |
|---------|--------|
| Aspect ratio | **9:16** (1080×1920 preferred) |
| Length | **15–45 seconds** (sweet spot for tips) |
| Format | MP4, H.264, AAC audio if needed |
| Text | Large, high contrast; assume **no sound** (burn in key text) |
| Safe zone | Keep text/logo inside centre ~80% (TikTok UI overlays edges) |
| End card | 2–3 s: “PocketLawyer.life” + optional “Free UK legal info chat” |

**Naming convention:**

```
pl-{topic-slug}-{YYYYMMDD}-{seq}.mp4
```

Example: `pl-section21-basics-20260601-01.mp4`

---

## 5. Manifest format (one JSON per video)

Each rendered video in `outbox/ready/` should have a matching manifest:

**File:** `outbox/ready/pl-section21-basics-20260601-01.json`

```json
{
  "id": "pl-section21-basics-20260601-01",
  "video_file": "pl-section21-basics-20260601-01.mp4",
  "title": "Section 21 notices — 3 things tenants should know",
  "caption": "Quick overview of Section 21 in England & Wales. General info only — not legal advice.\n\n#uklaw #tenant #renting #legalhelp #pocketlawyer",
  "hashtags": ["uklaw", "tenant", "renting", "legalhelp", "pocketlawyer"],
  "topic": "housing",
  "duration_seconds": 28,
  "created_at": "2026-06-01T14:30:00Z",
  "status": "ready",
  "posted_at": null,
  "tiktok_post_id": null,
  "notes": "Hook: 'Got a Section 21?' in first 2 seconds"
}
```

**Status values:** `draft` → `ready` → `posted` | `failed`

Your existing video form should either:

- Write this JSON when export completes, or
- Call a small script in `tools/` to generate it from form fields.

---

## 6. Integrating your existing video form (not Flask)

You already have a **video creation form** on this machine. Treat it as the **authoring UI**; this project wraps it with folders and conventions.

**Integration checklist:**

1. **Point output** to `workspace/{id}/` or directly to `outbox/ready/`.
2. **Fixed export resolution** 1080×1920 unless template says otherwise.
3. **Export manifest** alongside MP4 (see §5).
4. **Optional CLI hook** after render:
   ```bat
   python tools\validate_manifest.py outbox\ready\pl-section21-basics-20260601-01.json
   ```
5. **No network calls** during render unless you add geolocation/stock assets later.

If the form is WinForms, WPF, Electron, or a Python GUI — keep it as-is. New code in this repo should be **thin glue** (validation, file moves, upload queue), not a rewrite of the editor.

---

## 7. Workflow (phases)

### Phase 1 — Manual (do this first)

1. Create video in your form → save to `outbox/ready/`.
2. Watch MP4 locally; edit caption in JSON if needed.
3. Upload via **TikTok app** or **TikTok Studio** on phone/desktop.
4. Move files to `outbox/posted/`; set `"status": "posted"` and `"posted_at"` in JSON.

### Phase 2 — Batch helpers

- Script: list all `ready` videos missing validation.
- Script: generate a **upload checklist** markdown from manifests.
- Optional: thumbnail PNG extract (ffmpeg frame at 1s).

### Phase 3 — TikTok API (optional, later)

Only if you post frequently enough to justify app review:

- Register app at [TikTok for Developers](https://developers.tiktok.com/).
- Use **Content Posting API** with OAuth; store tokens in `.env` on **this PC only**.
- `tools/tiktok_upload.py` reads manifest → uploads → updates status.

Do **not** put TikTok secrets on the PocketLawyer.life server.

---

## 8. Environment variables (`.env.example`)

```env
# Paths (override if needed)
PL_CONTENT_ROOT=C:\PythonApps\TikTokVideoCreator
PL_OUTBOX_READY=C:\PythonApps\TikTokVideoCreator\outbox\ready

# Brand
PL_SITE_URL=https://pocketlawyer.life
PL_BRAND_NAME=Pocket Lawyer

# Phase 3 only — TikTok Content Posting API
# TIKTOK_CLIENT_KEY=
# TIKTOK_CLIENT_SECRET=
# TIKTOK_ACCESS_TOKEN=
# TIKTOK_REFRESH_TOKEN=
```

---

## 9. Content ideas aligned with Pocket Lawyer

Short, single-topic clips work best:

| Theme | Example hook |
|-------|----------------|
| Housing | “Landlord wants access — what’s reasonable?” |
| Work | “Red flags in a settlement agreement” |
| Consumer | “Before you pay that invoice…” |
| Family | “What ‘without prejudice’ actually means (overview)” |
| Product | “How I use Pocket Lawyer for a first draft letter” (screen recording) |

**Format pattern:**

1. **0–2 s** — Hook text (question or bold statement).
2. **3–25 s** — 2–3 bullet points or one screenshot walkthrough.
3. **25–30 s** — Disclaimer line + CTA + logo.

---

## 10. Cursor instructions (paste into Agent on the content PC)

When you open the new project in Cursor, start with something like:

```
Read docs/TikTok-Content-Project-Brief.md (or PROJECT-BRIEF.md at repo root).

This repo is TikTokVideoCreator — a local TikTok content pipeline for 
pocketlawyer.life. It is NOT the Flask web app.

I already have a video creation form in ./your-video-app/ (not Flask). 
Do not rewrite it unless I ask.

Please:
1. Create the folder structure from the brief if missing.
2. Add .gitignore, .env.example, README.md.
3. Add tools/validate_manifest.py for the JSON schema in the brief.
4. Add tools/archive_posted.py to move ready → posted after I confirm upload.
5. Wire hooks so my video app can output to outbox/ready/ with manifests.

Never connect to production databases or PocketLawyer.life server APIs.
```

Adjust paths if you name folders differently.

---

## 11. Syncing content from your main PC (optional)

**Do not** run SSH or live DB access from the content PC.

Simple options:

- **OneDrive / Google Drive / Syncthing** folder: drop screenshots + `copy/*.txt` into `sources/`.
- **USB / manual copy** once a week.
- **Git repo** for `sources/copy/` and `templates/` only (no MP4s in git — use `.gitignore`).

`.gitignore` should include:

```
.env
outbox/
workspace/
*.mp4
logs/
__pycache__/
```

---

## 12. Compliance & brand (UK)

- Pocket Lawyer provides **general legal information**, not regulated legal advice.
- Avoid implying solicitor–client relationship or guaranteed outcomes.
- Do not use real case details or identifiable user content.
- Link in bio to pocketlawyer.life; mention free tier / top-ups honestly.
- If TikTok restricts “legal services” ads, organic informational posts are still fine with clear disclaimers.

---

## 13. Success criteria

You’re done with **Phase 1** when:

- [ ] One folder per video in `outbox/ready/` with MP4 + JSON.
- [ ] Your existing form exports 1080×1920 without manual resizing.
- [ ] You’ve posted **3 test videos** manually and archived them in `outbox/posted/`.
- [ ] Disclaimer + CTA appear on every clip.

**Phase 2** when batch validation and checklist scripts run without errors.

**Phase 3** only after consistent weekly posting and API approval (if desired).

---

## 14. Quick reference — commands to add later

```bat
REM Validate all ready manifests
python tools\validate_manifest.py outbox\ready

REM Mark uploaded and archive (after manual TikTok upload)
python tools\archive_posted.py pl-section21-basics-20260601-01

REM Optional: extract thumbnail
ffmpeg -ss 00:00:01 -i outbox\ready\video.mp4 -frames:v 1 thumb.jpg
```

---

## 15. Copy checklist for this machine

1. Copy the **starter kit** folder to the content PC:
   - `docs/tiktok-starter/` → includes `tools/validate_manifest.py`, `tools/archive_posted.py`, `.env.example`, `.gitignore`, `manifests/example.json`
2. Copy **`docs/TikTok-Content-Project-Brief.md`** into the new project as `PROJECT-BRIEF.md`.
3. Copy your **video creation app** into `your-video-app/`.
4. Open the folder in **Cursor** and use §10 as the first agent prompt.
5. Remove `PL_ADMIN_*` / TikTok secrets from any PocketLawyer.life `.env` on other machines if duplicated.

**Quick test after copy:**

```bat
python tools\validate_manifest.py manifests\example.json --no-video-check
```

---

*Generated for PocketLawyer.life marketing workflow — separate from production web app and PocketLawyer.life-Admin.*
