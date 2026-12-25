# AGENTS.md

Instructions for humans and Cursor agents working on Ghar Ki Gita.

Read these files before any work, in this order:

1. [PROJECT_STATUS.md](PROJECT_STATUS.md)
2. [TASKS.md](TASKS.md)
3. [ARCHITECTURE.md](ARCHITECTURE.md)
4. [Ghar Ki Gita Product and Engineering Plan.md](Ghar%20Ki%20Gita%20Product%20and%20Engineering%20Plan.md)

If those files disagree, follow this order: the user's latest instruction, then ARCHITECTURE.md, then the product plan. Do not invent a new stack.

## Current gate

The local MVP is built. Cloud accounts are still missing.

Local mode uses demo sign-in, SQLite, and private files on disk. Production still needs Supabase, Google, and Sarvam.

## Product in one line

Read a verse, ask your family how they have lived it, and keep their voices.

Deadline: evening of 29 December 2026. Prove the ask, record, save, and play loop.

## How to work

- Work one milestone at a time. Finish its acceptance criteria before starting the next.
- Prefer a working end-to-end family voice memory over extra features.
- Do not overengineer. Do not add Redis, Celery, Kubernetes, GraphQL, or extra microservices.
- Keep the original audio. Never overwrite or transcode the original file in place.
- Protect family recordings. Private buckets, membership checks, short-lived signed URLs.
- Do not implement payments, coins, or other gamification in the MVP.
- Do not implement camera avatars, Google Drive backup, search, albums, co-keeper, magic link, phone OTP, or Android TWA unless the user asks after the core loop works.
- Commit only when the user asks. When they do, follow the repository git rules.
- After each completed milestone, update PROJECT_STATUS.md and TASKS.md.

## Cut order if late

Drop in this order: payments, coins, camera avatars, export, translation.

Keep: ask, record, save original audio, play, family privacy.

## Security rules

- Secrets never go in the repository. Use `.env` locally and host dashboards in production.
- Never commit family audio, database dumps, or export ZIPs.
- Never log tokens, invite secrets, signed URLs, transcripts, or translations.
- Browser uses the Supabase anon key for Google sign-in only. All data access goes through FastAPI.
- FastAPI uses the Supabase service role and must check membership on every family route. Return 404 for outsiders.
- Enable Row Level Security on every table with no public policies.
- Invite tokens are random, stored hashed, expiring, and revocable.
- Save the invite token from the URL hash before the Google redirect.
- Elder links open one question, require consent, and cannot hear other memories.
- Consent copy must say who can hear and export, and that Sarvam processes the audio.
- Rate-limit join, elder, and upload routes.
- Accounts are 18+ until parental consent exists.
- Never post a family member's voice or face without permission.
- AI never writes verses or speaks as Krishna.

## Audio rules

1. Record with `MediaRecorder` in a format the browser supports. Cap at 5 minutes.
2. Save the blob in IndexedDB before upload.
3. Upload with a signed URL to a server-chosen path.
4. Keep the original file untouched and store its SHA-256.
5. Worker makes a separate M4A playback copy, then transcribes.
6. Delete the phone copy only after the server confirms.
7. Saaras REST accepts 30 seconds. Use Saaras Batch for family answers.

## Sarvam rules

Live path uses three products:

- Saaras v4 Batch (`saaras:v4`, `mode=transcribe`) for family answers
- Sarvam Translate (`sarvam-translate:v1`) for transcripts when languages differ
- Bulbul v4 Flash (`bulbul:v4-flash`) for verse and question audio, generated once and cached

Sarvam 105B is optional and offline only, for drafting everyday examples that a human reviews.

Queue Sarvam work. Back off on 429. Poll Batch no faster than 5 seconds. Keep the API key on the server.

## Verse data

Import [anki38/gita-verses-dataset](https://github.com/anki38/gita-verses-dataset).

- Sanskrit, IAST, and Besant 1922: public domain
- Meanings, summaries, and glosses: CC BY 4.0
- Credit in the app and README: "Bhagavad Gita verse data from readgita.com" with a link to https://readgita.com
- Spot-check a sample of meanings before shipping

## Stack

- Frontend: React, Vite, vite-plugin-pwa, custom CSS, Cloudflare Pages
- Backend: FastAPI, Pydantic, psycopg 3, Render
- Worker: same Python package, ffmpeg, Postgres `FOR UPDATE SKIP LOCKED`
- Auth, database, files: Supabase
- CI: GitHub Actions

Repository root is `bg-sarvam`. Do not nest a second project folder.

## Windows workflow

This machine uses PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install "fastapi[standard]" "psycopg[binary,pool]" "pyjwt[crypto]" sarvamai
```

Frontend:

```powershell
cd web
npm install
npm run dev
```

Keep `.env`, `.venv/`, `node_modules/`, and `dist/` out of git.

## Milestone discipline

| Milestone | Date | Done when |
| --- | --- | --- |
| M1 Foundation | 25 Dec | Signed-in `/me`, `/health`, 700 verses, one stored Bulbul clip, no secrets in git |
| M2 Read the Gita | 26 Dec | Phone user can read, listen, tap Done, see progress |
| M3 Family space | 27 Dec | Two accounts share a family; pending and outsider see nothing private |
| M4 Keep the voice | 28 Dec | Original audio stored with checksum; family can play; outsider cannot |
| M5 Elder link and Sarvam | 28 Dec | Elder records on their phone; keeper approves; family hears voice and later transcript |
| M6 Ship | 29 Dec | Live demo URL, README, fail-closed security tests |

Details and checklists live in TASKS.md.

## Out of scope until asked

- Razorpay or any payment
- Coin ledger or spending
- Editing ARCHITECTURE.md to add services the MVP does not need
- Starting the next milestone while the current one is unaccepted
