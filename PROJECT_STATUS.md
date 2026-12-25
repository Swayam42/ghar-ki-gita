# PROJECT_STATUS.md

Last updated: 25 December 2026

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
- Opening a verse no longer queues Bulbul. Listen asks for one cached clip
- Family answers use Saaras Batch only. Repeat confirm does not start a second job
- Backend tests: 9 passed, including privacy and Sarvam credit guards
- `/health` reports 700 verses and `sarvam: false` until a key is set

## Still needed for production

- GitHub, Supabase, Google OAuth, Sarvam key, Cloudflare Pages, Render
- Apply the Postgres migration
- Switch `APP_MODE=production`
- Live deploy, README video, hackathon posts

## UI note

The PWA uses an off-white field, Source Sans 3, and Tiro Devanagari Sanskrit. Glass surfaces sit on the nav, verse sheet, and dock. The landing page shows hand-drawn Krishna and family art, the product features, and separate Log in and Sign up pages. Dark and text size stay in Me.

## Milestone board

| Milestone | Date | Status |
| --- | --- | --- |
| M1 Foundation | 25 Dec | Local complete. Cloud accounts pending |
| M2 Read the Gita | 26 Dec | Local complete |
| M3 Family space | 27 Dec | Local complete |
| M4 Keep the voice | 28 Dec | Local complete |
| M5 Elder link and Sarvam | 28 Dec | Code path complete. Live Sarvam still needs an API key |
| M6 Ship | 29 Dec | README drafted. Deploy pending |
