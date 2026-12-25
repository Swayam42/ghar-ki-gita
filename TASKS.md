# TASKS.md

Local MVP is built. Check production items only after accounts exist.

## M1 Foundation (25 Dec)

Status: local complete, cloud pending

- [x] Repo skeleton, `.gitignore`, `.env.example`
- [x] FastAPI `/health`, demo `/me`, verse import
- [x] Separate local sign-up and log-in, with a return code
- [x] Family join code, pending approval, keeper rotate
- [x] Supabase JWT verify, private bucket setup script, and production fail-closed config
- [x] 700 verses in the local database
- [ ] GitHub repository
- [ ] Supabase project, Google OAuth, Sarvam key
- [ ] Cloudflare Pages and Render
- [ ] One stored Bulbul clip (needs `SARVAM_API_KEY`)

## M2 Read the Gita (26 Dec)

Status: local complete

- [x] Today, chapters, verse, Done, progress, Listen fallback
- [x] Play/pause timeline on each verse. One cached Bulbul clip is reused on later listens
- [x] Previous/next verse, Done toast from the top, tabbed verse page
- [x] PWA shell
- [x] Editorial theme, 16 px text, 48 px targets

## M3 Family space (27 Dec)

Status: local complete

- [x] Create family, invite, pending approval, keeper tools
- [x] Short family code for join, hashed and sealed, keeper-only
- [x] Outsider family routes return 404

## M4 Keep the voice (28 Dec)

Status: local complete

- [x] Ask, consent, IndexedDB, signed upload, confirm, checksum
- [x] Original kept, playback URL, delete own recording

## M5 Elder link and Sarvam (28 Dec)

Status: elder page and worker path complete, live Sarvam pending key

- [x] No-login elder page
- [x] Keeper approval path
- [x] Worker processes answers
- [x] Saaras Batch, Translate, and Bulbul client with cache, queue, and backoff
- [ ] Live Saaras / Translate / Bulbul with a real key

## M6 Ship (29 Dec)

Status: pending deploy

- [x] README setup steps
- [x] Local security check for outsider access
- [ ] Production URL
- [ ] Demo video

## Out of MVP

Payments, coins, camera avatars, Drive backup, search, albums, co-keeper, magic link, phone OTP, Android TWA.
