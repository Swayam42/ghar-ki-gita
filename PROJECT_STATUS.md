# PROJECT_STATUS.md

Last updated: 26 December 2026

## Snapshot

| Item | State |
| --- | --- |
| Product | Ghar Ki Gita |
| Deadline | Evening of 29 December 2026 |
| Current gate | Local loop and live Sarvam are working. Supabase, Google, and a public deploy are still missing |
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
- `supabase/migrations/003_family_codes.sql`
- `supabase/migrations/004_private_storage.sql`
- `supabase/migrations/005_email_login.sql`
- `supabase/migrations/006_presence.sql`
- `supabase/migrations/007_answer_translations.sql`
- 700 imported verses
- Local SQLite + private file storage for development
- Sarvam worker path: Saaras v4 Batch, Translate, Bulbul v4 Flash, cache and one-job queue

## Local verification

- Sign up creates an account with email and a password. Log in restores that account and does not create a new one
- Today, Done, chapters, and verse screens work
- Family create issues a WhatsApp join link and QR. Tapping the link, then signing up or logging in, joins that family as an active member. A typed family code is backup only and still waits for the keeper. Members never see the code
- Elder link opens one question with consent
- Original audio upload stores a checksum and becomes playable
- Outsider family access returns 404
- Landing, Today, Family, Me, chapters, and verse screens checked in the browser
- PWA manifest and service worker load in local dev
- Opening a verse no longer queues Bulbul. Listen asks for one cached Sanskrit clip and later plays reuse that file
- Each verse has a play/pause timeline. The recitation uses Bulbul v4 Flash once, then the stored MP3
- Family answers use Saaras Batch only. Repeat confirm does not start a second job
- Backend tests: 20 passed, including privacy, cache reuse, verse neighbors, Sarvam credit guards, email login restore, older-account upgrade, family-code join, invite-link join, who is here, and private translation
- Browser: sign out landed at the top of the homepage, a new account saw Start 1.1, Family used one invite control with WhatsApp, Link, and Nearby, two members saw each other as here, and Ask to share sent a question
- Elder link uses the dark dotted theme. Voices are filed under the verse, then under the person who spoke. A translate icon switches a transcript into the member's language
- Browser: an invite link opened signup, a new account filled in details, and landed inside Link House with no keeper wait. Logging in from the same link also entered the family. The joined member could read memories and did not see the family code
- `/health` reports 700 verses, Sarvam on, and cached Bulbul clips
- Live Listen plays the cached Bulbul v4 Flash recitation of verse 1.1
- Live Saaras Batch returned a transcript. Live Sarvam Translate returned Hindi text
- A 15-second local recording of Listen is at `demo/ghar-ki-gita-15s.mp4`

## Still needed for production

- GitHub, Supabase, Google OAuth, Cloudflare Pages, Render
- Apply the Postgres migrations, including family codes, email login fields, presence, answer translations, and private buckets
- Switch `APP_MODE=production` after Google OAuth is configured
- Live deploy, README video, hackathon posts

## UI note

The signed-in house uses the same dark field as the landing page. The dots are faint, drift slowly, and brighten around the pointer. Type is Space Grotesk, DotGothic16 kickers, and Tiro Devanagari Sanskrit. Home is an interactive family board: streak, Start or Continue, people who are here, read-ask-keep steps, listen, Done, a closer real-life reading of the verse, and action tiles. Family keeps one invite control: WhatsApp, Link, or Nearby. Members who are in the app can see each other and ask someone to share. The top bar and dock shrink after scroll, and pages fade in. Each verse keeps the Sanskrit, a play/pause timeline, and tabs for meaning, real life, and ask. Previous and next move through the 700 verses, and Done drops a confirmation from the top. The landing, login, and signup pages keep the transparent white pencil drawings of Krishna and the family. Text size stays in Me. Sign out returns to the top of the homepage.

## Milestone board

| Milestone | Date | Status |
| --- | --- | --- |
| M1 Foundation | 25 Dec | Local complete. Cloud accounts pending |
| M2 Read the Gita | 26 Dec | Local complete |
| M3 Family space | 27 Dec | Local complete |
| M4 Keep the voice | 28 Dec | Local complete |
| M5 Elder link and Sarvam | 28 Dec | Live Bulbul, Saaras Batch, and Translate verified locally |
| M6 Ship | 29 Dec | README drafted. Deploy pending |
