# ARCHITECTURE.md

Ghar Ki Gita technical architecture for the 29 December 2026 MVP.

This document is the implementation contract. Keep it small. One PWA, one API, one worker, one Supabase project.

## 1. Final technical architecture

```mermaid
flowchart LR
  PWA[ReactPWA]
  Auth[SupabaseAuth]
  Store[SupabaseStorage]
  API[FastAPI]
  DB[SupabasePostgres]
  Worker[PythonWorker]
  Sarvam[SarvamAI]

  PWA -->|GoogleSignIn| Auth
  PWA -->|signedUploadDownload| Store
  PWA -->|HTTPS_JWT| API
  API --> DB
  API --> Store
  Worker -->|SKIP_LOCKED| DB
  Worker --> Store
  Worker --> Sarvam
```

### Layers

| Layer | Choice |
| --- | --- |
| Frontend | React, Vite, vite-plugin-pwa, MUI with Material 3 colours |
| Backend | FastAPI, Pydantic, psycopg 3 |
| Auth, database, files | Supabase |
| Jobs | Postgres `jobs` table with `FOR UPDATE SKIP LOCKED` |
| Worker | Same Python package, second process, ffmpeg |
| Hosting | Cloudflare Pages for the PWA, Render for API and worker |
| CI | GitHub Actions: lint, tests, frontend build |

The browser never talks to Postgres. FastAPI uses the Supabase service role and enforces membership itself. The anon key is used only for Google sign-in.

### Runtime split

- API: auth, membership, signed URLs, metadata, job enqueue. Stay request/response.
- Worker: ffprobe, M4A playback copy, Saaras Batch, Translate, Bulbul cache, ZIP export.
- Local: run API and worker as two processes.
- Production: Render web service for the API, Render background worker for the worker. Same repo and env vars.

### Languages

- MVP UI: English and Hindi.
- Verses: Sanskrit and IAST, with English and Hindi meaning.
- Elder speech: any Saaras language. Keep the transcript in the spoken language. Translate when the reader language differs.

### Out of MVP

Razorpay, coins, camera avatars, Google Drive backup, search, albums, co-keeper, magic link, phone OTP, Android TWA.

## 2. Repository structure

Keep the current folder `bg-sarvam`. Do not nest a second project root.

```text
bg-sarvam/
  AGENTS.md
  ARCHITECTURE.md
  PROJECT_STATUS.md
  TASKS.md
  README.md
  .gitignore
  .github/workflows/ci.yml
  web/
    src/screens/            Today, Verses, Family, Me, Elder, Join
    src/lib/                api, auth, indexeddb, recorder
  api/
    app/                    FastAPI routers, auth, db, storage
    worker/                 job claim loop
    scripts/                import verses, generate verse audio
    tests/
    requirements.txt
  supabase/migrations/      SQL only
  data/verses/              imported public verse JSON, never family audio
```

Secrets stay in `.env` locally and in host dashboards. Never commit family audio, dumps, or keys.

## 3. Database schema and relationships

Skip `coin_ledger` in the MVP. Add only fields the core loop needs.

### Relationships

- `profiles.id` equals `auth.users.id`.
- One keeper creates a family and holds an active keeper membership.
- A question belongs to one family and one verse.
- An elder invite belongs to one question.
- An answer belongs to one question and the same family.
- Jobs point at an answer or an export.

```mermaid
erDiagram
  profiles ||--o{ memberships : joins
  families ||--o{ memberships : has
  families ||--o{ questions : asks
  verses ||--o{ questions : about
  verses ||--o{ verse_content : localized
  questions ||--o{ answers : receives
  questions ||--o{ invites : elderLink
  families ||--o{ invites : memberLink
  families ||--o{ exports : backup
  answers ||--o{ jobs : process
  exports ||--o{ jobs : process
```

### Answer status

`uploading` -> `processing` -> `pending_review` for elder answers, or `ready` for member and keeper answers.

Also: `rejected`, `failed`. Soft-delete with `deleted_at`.

### Proposed SQL

```sql
create table profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null,
  avatar_kind text not null default 'preset'
    check (avatar_kind in ('preset', 'photo')),
  avatar_path text,
  language text not null default 'en',
  daily_target int not null default 3 check (daily_target between 1 and 50),
  timezone text not null default 'Asia/Kolkata',
  adult_confirmed_at timestamptz,
  created_at timestamptz not null default now()
);

create table families (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null unique,
  created_by uuid not null references profiles(id),
  created_at timestamptz not null default now()
);

create table memberships (
  family_id uuid not null references families(id) on delete cascade,
  user_id uuid not null references profiles(id) on delete cascade,
  role text not null check (role in ('keeper', 'member')),
  status text not null check (status in ('pending', 'active', 'removed')),
  created_at timestamptz not null default now(),
  primary key (family_id, user_id)
);

create table verses (
  id int primary key generated always as identity,
  chapter int not null,
  verse int not null,
  sanskrit text not null,
  iast text,
  meaning_en text not null,
  meaning_hi text,
  unique (chapter, verse)
);

create table verse_content (
  verse_id int not null references verses(id) on delete cascade,
  lang text not null,
  example text,
  audio_path text,
  reviewed boolean not null default false,
  primary key (verse_id, lang)
);

create table questions (
  id uuid primary key default gen_random_uuid(),
  family_id uuid not null references families(id) on delete cascade,
  verse_id int not null references verses(id),
  asked_by uuid references profiles(id) on delete set null,
  body text not null,
  audio_path text,
  created_at timestamptz not null default now(),
  unique (id, family_id)
);

create table invites (
  id uuid primary key default gen_random_uuid(),
  family_id uuid not null references families(id) on delete cascade,
  question_id uuid,
  kind text not null check (kind in ('member', 'elder')),
  token_hash text not null unique,
  created_by uuid references profiles(id) on delete set null,
  uses int not null default 0,
  max_uses int not null default 1,
  expires_at timestamptz not null,
  revoked_at timestamptz,
  created_at timestamptz not null default now(),
  foreign key (question_id, family_id) references questions(id, family_id)
);

create table answers (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null,
  family_id uuid not null,
  speaker_name text not null,
  speaker_id uuid references profiles(id) on delete set null,
  original_path text not null,
  playback_path text,
  sha256 text,
  duration_s int,
  transcript text,
  translation text,
  lang text,
  status text not null default 'uploading'
    check (status in (
      'uploading', 'processing', 'pending_review',
      'ready', 'rejected', 'failed'
    )),
  consent_at timestamptz not null,
  approved_by uuid references profiles(id) on delete set null,
  approved_at timestamptz,
  created_at timestamptz not null default now(),
  deleted_at timestamptz,
  foreign key (question_id, family_id)
    references questions(id, family_id) on delete cascade
);

create table reads (
  user_id uuid not null references profiles(id) on delete cascade,
  verse_id int not null references verses(id),
  read_on date not null,
  primary key (user_id, verse_id, read_on)
);

create table jobs (
  id uuid primary key default gen_random_uuid(),
  kind text not null,
  ref_id uuid not null,
  status text not null default 'queued',
  attempts int not null default 0,
  locked_at timestamptz,
  error text,
  created_at timestamptz not null default now(),
  unique (kind, ref_id)
);

create table exports (
  id uuid primary key default gen_random_uuid(),
  family_id uuid not null references families(id) on delete cascade,
  requested_by uuid not null references profiles(id),
  status text not null default 'queued',
  zip_path text,
  expires_at timestamptz,
  created_at timestamptz not null default now()
);

create table audit_log (
  id bigserial primary key,
  family_id uuid,
  actor_id uuid,
  action text not null,
  at timestamptz not null default now()
);

create index on memberships (user_id);
create index on answers (family_id, created_at desc);
create index on reads (user_id, read_on);
create index on jobs (status);
```

Enable Row Level Security on every table with no public policies. The browser key reads nothing.

Job kinds for MVP: `process_answer`, `build_export`, `generate_question_audio`.

### Verse data

Import [anki38/gita-verses-dataset](https://github.com/anki38/gita-verses-dataset).

- Sanskrit, IAST, Besant 1922: public domain
- Meanings, summaries, glosses: CC BY 4.0
- Credit: "Bhagavad Gita verse data from readgita.com" with a link to https://readgita.com
- If a dedicated everyday example is missing, use the dataset one-line summary and mark `reviewed = false`
- Spot-check a sample of meanings

## 4. Authentication and authorization

### Sign-in

Google through Supabase Auth. FastAPI verifies the JWT on every private route. First login creates a profile. The user must confirm 18+ before creating or joining a family. Local mode uses a separate sign-up and log-in. Sign-up takes an email and a password the person chooses. The password is stored as a PBKDF2 hash. Log-in restores that account and never creates a new one. An older local account can move to email login once.

### Roles

| Action | Keeper | Active member | Pending member | Elder with link |
| --- | --- | --- | --- | --- |
| Hear approved family memories | Yes | Yes | No | No |
| Ask a question | Yes | Yes | No | No |
| Record an answer | Yes | Yes | No | One question only |
| Invite and approve | Yes | No | No | No |
| Remove members, revoke links | Yes | No | No | No |
| Export everything | Yes | No | No | No |
| Delete own recording | Yes | Yes | No | By asking the keeper |

### Checks

- Family routes use a membership dependency and return 404 for outsiders.
- Invite tokens: 32-byte random, stored as SHA-256, 7-day expiry, revocable.
- Member invite URL: `/join/{slug}#{token}`. The slug is decoration. The token is the secret. This is the main join path: WhatsApp link or QR. The person taps, signs up or logs in, and joins as an active member.
- Family join code: 8 characters, hashed for lookup, sealed for the keeper, rotatable. Backup only, for when a link cannot be opened. Join stays pending until the keeper approves.
- Save the hash token in `sessionStorage` before the Google redirect.
- Elder session: FastAPI validates the invite, then issues a short-lived elder token scoped to that question.
- Keeper re-authenticates before export.
- Rate-limit join, elder, and upload routes.

### API surface

| Method | Path |
| --- | --- |
| GET | `/health` |
| GET, PATCH | `/me` |
| GET | `/verses`, `/verses/{id}` |
| POST | `/reads` |
| POST, GET | `/families`, `/families/{id}/memories` |
| POST, DELETE | `/families/{id}/invites` |
| POST | `/join` |
| POST | `/families/{id}/join-code` |
| POST, DELETE | `/families/{id}/members/{user}` |
| POST | `/families/{id}/questions` |
| POST | `/families/{id}/answers`, `/families/{id}/answers/{id}/confirm` |
| GET | `/families/{id}/answers/{id}/audio` |
| POST | `/families/{id}/answers/{id}/approve` |
| DELETE | `/families/{id}/answers/{id}` |
| POST | `/elder/session`, `/elder/answer`, `/elder/answer/confirm` |
| POST | `/families/{id}/exports` |

## 5. Secure audio upload and storage

Goal: never lose a confirmed recording, never expose family audio.

```mermaid
sequenceDiagram
  participant Phone
  participant API
  participant Storage
  participant Worker

  Phone->>Phone: MediaRecorder_then_IndexedDB
  Phone->>API: createAnswer_and_requestUpload
  API->>Phone: signedUploadUrl
  Phone->>Storage: PUT_original
  Phone->>API: confirmUpload
  API->>Storage: head_and_checksum
  API->>Worker: enqueueProcessAnswer
  Worker->>Storage: writePlaybackM4A
  Worker->>API: transcript_ready
  Phone->>Phone: deleteLocalCopy_after_confirm
```

### Rules

1. Record with `MediaRecorder` in a browser-supported format. Cap at 5 minutes.
2. Save the blob in IndexedDB before upload. Retry until the server confirms.
3. FastAPI creates the answer row and a signed upload URL for a server-chosen path: `families/{family_id}/answers/{answer_id}/original.{ext}`.
4. Private bucket. Client never lists files. Download URLs expire in minutes.
5. Confirm step: size, ffprobe type and duration, SHA-256. Reject junk. Keep the original bytes untouched.
6. Worker writes a separate M4A playback copy. Playback can start from the original if the copy is not ready.
7. Delete the phone copy only after confirm.
8. MVP avatars are presets. If a photo is added later, re-encode, strip EXIF, 5 MB limit.
9. Test Android Chrome, iPhone Safari, and WhatsApp in-app browser.

### Buckets

All private:

- `family-audio`
- `verse-audio`
- `exports`

Signed upload URLs from Supabase last 2 hours. Confirm and retry must handle expiry by requesting a new URL for the same answer.

## 6. Sarvam AI integration strategy

Use three Sarvam products in the live path. Keep Sarvam 105B offline and optional.

| Product | Model | Job | When |
| --- | --- | --- | --- |
| Saaras Batch | `saaras:v4`, `mode=transcribe` | Elder or member audio to text | After upload confirm |
| Sarvam Translate | `sarvam-translate:v1` | Transcript to reader language | Once per answer, if languages differ |
| Bulbul | `bulbul:v4-flash`, REST, MP3 | Read verses and questions | Generate once, store, reuse |
| Sarvam 105B | `sarvam-105b` | Draft everyday examples | Offline, then human review |

### Why Batch for answers

Saaras REST accepts 30 seconds. Family answers are capped at 5 minutes, so every family answer uses Batch. One file per job is enough. Poll no faster than 5 seconds. Store transcript and detected language. Audio plays before text is ready.

### Translate

Verse meanings come from the dataset first. Translate fills transcript gaps. Chunk at 2,000 characters. Use `sarvam-translate:v1` for 22-language coverage.

### Bulbul

REST returns base64 audio. Decode and store MP3. Max 2,500 characters per request. Generate verse audio offline or on first Listen, then cache on `verse_content.audio_path`. Always set `model` and `speaker` explicitly.

### Limits and safety

- One server-side API key. Never ship it to the browser.
- Pay-as-you-go, shared across the account: Batch 20/min, Translate 60/min, TTS 150/min.
- Queue work. Back off on 429.
- Consent copy must say Sarvam processes the audio.
- AI never writes verses or speaks as Krishna.
- 105B never sits in the request path.

## 7. MVP feature priorities

### Must ship

- Google sign-in, 18+ gate, profile name and preset avatar
- 18 chapters, 700 verses, meaning, Listen
- Today: read, Done, progress
- Create family, WhatsApp join link or QR, invite-link join, keeper approval for the typed backup code
- Ask about a verse, elder link, consent, record, save original, play
- Member record path
- Keeper approval of elder answers
- Transcript when Saaras finishes
- Private storage and membership checks
- Live deploy, README, demo path

### Ship if the loop already works

- Hindi UI
- Translation of transcripts
- Daily target
- Installable PWA and cached verse text
- ZIP export with original, playback, and transcript
- Delete recording and leave family

### Cut first if late

Payments, coins, camera avatars, export, translation.

The demo that must work: read a verse, send one elder link, hear the answer, see it under the verse.

### UI notes

Three bottom tabs: Today, Family, Me. Material 3 colours from the product plan. 16 px minimum text, 48 px touch targets, labels beside icons, Noto fonts for Odia and Devanagari, one main action per screen.

Theme tokens:

| Token | Light | Dark |
| --- | --- | --- |
| Primary | `#9A4600` | `#FFB68B` |
| Primary container | `#FFDBC8` | `#753400` |
| Secondary | `#00677D` | `#5DD5F9` |
| Surface | `#FFF8F5` | `#19120D` |
| Text | `#221A15` | `#F0DFD6` |

## 8. Potential technical risks

- WhatsApp and iOS browsers use different `MediaRecorder` mime types. Always store the original format.
- Invite token is lost on Google redirect if the hash is not saved first.
- Render free instances sleep. First load can miss the 2.5 s target.
- Supabase Free has 1 GB storage, no automatic backups, and pauses after inactivity. Fine for a demo, not for real families.
- Saaras Batch can take minutes. UI must show transcript pending.
- ffmpeg and ffprobe must exist on the worker host.
- Signed upload URLs last 2 hours. Confirm and retry must handle expiry.
- Verse audio generated in a burst can hit TTS rate limits. Generate offline and cache.
- Verse licence attribution must appear in the app and README.
- No family voice or face in public posts without permission.

## 9. Six implementation milestones

Each milestone ends with a commit when the user asks, and an acceptance check on a phone-sized viewport.

### M1 Foundation (25 Dec)

Accounts: GitHub, Supabase, Google OAuth, Sarvam key, Cloudflare Pages, Render. Repo skeleton, env template, health route, Google login, verse import.

Accept when: a signed-in user hits `/me`; `/health` is up; 700 verses exist in Postgres; one Bulbul clip is generated and stored; secrets are not in git.

### M2 Read the Gita (26 Dec)

Today, chapter list, verse screen, Done, progress, Listen from cached audio, PWA shell, saffron and peacock theme, 16 px text, 48 px targets.

Accept when: on a phone, a user can open Today, read a verse, play audio, tap Done, and see progress change. Verse text still opens after a refresh.

### M3 Family space (27 Dec)

Create family, member invite, join, pending approval, keeper approve and remove, preset avatars, Family tab empty state.

Accept when: two Google accounts can share one family; a pending user sees nothing private; an outsider gets 404 on family memories.

### M4 Keep the voice (28 Dec, first half)

Ask a question, member and elder record path at API level, consent, IndexedDB, signed upload, confirm, original stored, playback, delete own recording.

Accept when: a recording survives refresh, the original file is in private storage with checksum, a family member can play it, and an outsider cannot get a download URL.

### M5 Elder link and Sarvam (28 Dec, second half)

No-login elder page, one-question expiry, keeper approval, Saaras Batch transcript, Translate if time, question audio with Bulbul.

Accept when: an elder on their own phone can open the link, consent, record, and send; the keeper approves; the family hears the voice and later sees a transcript.

### M6 Ship (29 Dec)

ZIP export if the loop is stable, security tests, rate limits, README, deploy, demo script.

Accept when: production URL works for the 90-second demo; README has setup steps; export downloads if included; outsider and revoked-link tests fail closed.

If a day slips, drop M6 extras before touching M4 or M5.

## Family export layout

Include this in M6 only if the voice loop already works.

```text
GharKiGita_<family>_<date>/
  index.html
  manifest.json
  chapter-02/
    verse-047/
      2026-12-28_Dadi.m4a
      2026-12-28_Dadi.original.webm
      2026-12-28_Dadi.txt
```

Clean names before using them as file paths. The download link expires in 24 hours. Tell the keeper the ZIP is not encrypted.
