# TASKS.md

Local MVP is built. Check production items only after accounts exist.

## M1 Foundation (25 Dec)

Status: local complete, cloud pending

- [x] Repo skeleton, `.gitignore`, `.env.example`
- [x] FastAPI `/health`, demo `/me`, verse import
- [x] Separate local sign-up and log-in, with email and a password
- [x] Family join code, keeper rotate. Invite-link join is immediate. Code join stays pending
- [x] Supabase JWT verify, private bucket setup script, and production fail-closed config
- [x] 700 verses in the local database
- [ ] GitHub repository
- [ ] Supabase project, Google OAuth, Sarvam key
- [ ] Cloudflare Pages and Render
- [x] One stored Bulbul clip (needs `SARVAM_API_KEY`)

## M2 Read the Gita (26 Dec)

Status: local complete

- [x] Today, chapters, verse, Done, progress, Listen fallback
- [x] Play/pause timeline on each verse. One cached Bulbul clip is reused on later listens
- [x] Previous/next verse, Done toast from the top, tabbed verse page
- [x] PWA shell
- [x] Editorial theme, 16 px text, 48 px targets

## M3 Family space (27 Dec)

Status: local complete

- [x] Create family, invite, keeper tools
- [x] WhatsApp join link and QR as the main invite path. Signup or login from that link joins the family
- [x] Short family code for join, hashed and sealed, keeper-only backup. Code join stays pending until the keeper approves
- [x] Outsider family routes return 404
- [x] Family invite is one control: WhatsApp, Link, or Nearby
- [x] Members who are in the app can see who is here and ask them to share

## M4 Keep the voice (28 Dec)

Status: local complete

- [x] Ask, consent, IndexedDB, signed upload, confirm, checksum
- [x] Original kept, playback URL, delete own recording

## M5 Elder link and Sarvam (28 Dec)

Status: elder page and worker path complete. Live Bulbul, Saaras Batch, and Translate answered

- [x] No-login elder page
- [x] Keeper approval path
- [x] Worker processes answers
- [x] Saaras Batch, Translate, and Bulbul client with cache, queue, and backoff
- [x] Live Saaras / Translate / Bulbul with a real key
- [x] Elder page matches the dark house
- [x] Voices are filed under the verse and the speaker
- [x] Transcripts can be shown in the member's language

## M6 Ship (29 Dec)

Status: pending deploy

- [x] README setup steps
- [x] Local security check for outsider access
- [ ] Production URL
- [x] 15-second local demo recording of Listen

## Out of MVP

Payments, coins, camera avatars, Drive backup, search, albums, co-keeper, magic link, phone OTP, Android TWA.
