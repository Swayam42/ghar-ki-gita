# Ghar Ki Gita

Read a verse, ask your family how they have lived it, and keep their voices.

This repository holds the MVP: a React PWA, a FastAPI service, a background worker, and local storage so the family loop can run before cloud accounts exist.

## What works locally

- Demo sign-in (until Google + Supabase are connected)
- All 700 verses with meaning, Listen, and a real-life example
- Today, chapters, Done, progress
- Create a family, invite, approve
- Ask a question, record, keep the original audio, play it back
- Elder link with no account
- ZIP export of approved memories

Sarvam Saaras Batch, Translate, and Bulbul v4 Flash run when `SARVAM_API_KEY` is set. A signed-in Listen generates one calm Sanskrit recitation per verse, stores the MP3, and later plays reuse that file. Family answers always use Batch, never a second REST transcription. Without a key, Listen uses the phone's speech voice and transcripts stay pending.

To cache the first verse clip after adding a key:

```powershell
.\.venv\Scripts\Activate.ps1
python api\scripts\generate_verse_audio.py --chapter 1 --verse 1
```

## Setup on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r api\requirements.txt
copy .env.example .env
cd web
npm install
```

Start the API:

```powershell
.\.venv\Scripts\Activate.ps1
cd api
python -m uvicorn app.main:app --reload --port 8000
```

Start the PWA:

```powershell
cd web
npm run dev
```

Open http://localhost:5173

The API also starts the worker thread in local mode.

## Verse credit

Bhagavad Gita verse data from [readgita.com](https://readgita.com). Meanings are CC BY 4.0. Sanskrit and IAST are public domain.

## Privacy

Family recordings stay in private storage. Download links expire. Do not commit `.env`, audio, or database files.

## Production later

Set `APP_MODE=production`, add Supabase and Sarvam keys, apply `supabase/migrations/001_init.sql` and `supabase/migrations/002_sarvam_jobs.sql`, and host the PWA and API as described in [ARCHITECTURE.md](ARCHITECTURE.md).
