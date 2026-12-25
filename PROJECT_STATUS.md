# PROJECT_STATUS.md

Last updated: 26 December 2026

## Snapshot

| Item | State |
| --- | --- |
| Product | Ghar Ki Gita |
| Deadline | Evening of 29 December 2026 |
| Current gate | Local MVP is running. Cloud accounts are still not connected |
| Application code | Built |
| Git repository | Initialized locally on `main`. No remote yet |
| Accounts | None created yet |
| Current milestone | Local end-to-end loop works. Production deploy is still open |

## What exists

- Architecture docs
- `web/` React PWA
- `api/` FastAPI + worker
- `supabase/migrations/001_init.sql`
- `supabase/migrations/002_sarvam_jobs.sql`
- 700 imported verses
- Local SQLite + private file storage for development
- Sarvam worker path: Saaras v4 Batch, Translate, Bulbul v4 Flash, cache and one-job queue

## Local verification

- Demo sign-in works
- Today, Done, chapters, and verse screens work
- Family create works
- Elder link opens one question with consent
- Original audio upload stores a checksum and becomes playable
- Outsider family access returns 404
- Landing, Today, Family, Me, chapters, and verse screens checked in the browser
- PWA manifest and service worker load in local dev
- Opening a verse no longer queues Bulbul. Listen asks for one cached Sanskrit clip and later plays reuse that file
- Each verse has a play/pause timeline. The recitation uses Bulbul v4 Flash once, then the stored MP3
- Family answers use Saaras Batch only. Repeat confirm does not start a second job
- Backend tests: 14 passed, including privacy, cache reuse, verse neighbors, and Sarvam credit guards
- `/health` reports 700 verses. Live Bulbul still needs a first successful Listen after the key is set

## Still needed for production

- GitHub, Supabase, Google OAuth, Sarvam key, Cloudflare Pages, Render
- Apply the Postgres migration
- Switch `APP_MODE=production`
- Live deploy, README video, hackathon posts

## UI note

The signed-in house uses the same dark field as the landing page. The dots are faint, drift slowly, and brighten around the pointer. Type is Space Grotesk, DotGothic16 kickers, and Tiro Devanagari Sanskrit. Home is an interactive family board: streak, continue verse, people, read-ask-keep steps, listen, Done, a real-life reading of the verse, and action tiles for ask, memories, invite, verses, and Me. Each verse keeps the Sanskrit, a play/pause timeline, and tabs for meaning, real life, and ask. Previous and next move through the 700 verses, and Done drops a confirmation from the top. The landing, login, and signup pages keep the transparent white pencil drawings of Krishna and the family. Text size stays in Me.

## Milestone board

| Milestone | Date | Status |
| --- | --- | --- |
| M1 Foundation | 25 Dec | Local complete. Cloud accounts pending |
| M2 Read the Gita | 26 Dec | Local complete |
| M3 Family space | 27 Dec | Local complete |
| M4 Keep the voice | 28 Dec | Local complete |
| M5 Elder link and Sarvam | 28 Dec | Code path complete. Live Sarvam still needs an API key |
| M6 Ship | 29 Dec | README drafted. Deploy pending |
