# Ghar Ki Gita: Product and Engineering Plan

*Call Family More track · prepared 25 December 2026 · a plan, nothing here is built yet*

## Summary

**Read a verse, ask your family how they have lived it, and keep their voices.**

The product has three promises:

1. All 700 verses, with a plain meaning and an everyday example.
2. A private family space where elders answer in their own voice.
3. Your memories stay yours: the family can export everything at any time, free.

The full vision is a product that takes weeks. By 29 December, ship the smallest version that proves promise 2. Treat the evening of the 29th as the deadline.

## Scoring plan

| Points | What | Your action |
| --- | --- | --- |
| 25 | Shipped | README with setup steps, live link, demo video |
| 30 | 3 Sarvam products in the code | Saaras, Sarvam Translate, Bulbul (Sarvam 105B is a fourth) |
| 15 | Build streak | Commit on the 25th, 26th, 27th, 28th and 29th |
| 20 | Sharing | **5 posts, 4 points each.** One per day |
| 10 | Product feedback | Fill the form with your registered email |

The leaderboard is 10% of the final score. Judges’ review is the rest, so a flow that works matters most.

Posts: tag @SarvamAI and @SarvamForDevs, add #SarvamYearEndHackathon, then submit each link on the event page. Never post a family member’s voice or face without permission.

## Features by phase

| Area | Hackathon (by 29th) | Public launch | Later |
| --- | --- | --- | --- |
| Sign in | Google | Email magic link too | Phone OTP |
| Gita | 18 chapters, 700 verses | Reviewed examples for all | More languages |
| Habit | Target, progress, streak | Reminders | Reading plans |
| Coins | Earn only | Spend on themes and frames | Buying coins, after legal advice |
| Family | Create, invite, approve, remove | Co-keeper, ownership transfer | Multiple families |
| Profile | Preset, camera or upload | Crop and edit |  |
| Memories | Record, save, play, transcript | Search, albums by person | Printed book |
| Backup | ZIP download | Save to Google Drive | Scheduled backups |
| Payments | Razorpay test mode, only if time | Family plan | Play Billing on Android |

## Roles

| Action | Keeper (creator) | Member | Elder with link |
| --- | --- | --- | --- |
| Hear family memories | Yes | Yes | No |
| Ask a question | Yes | Yes | No |
| Record an answer | Yes | Yes | One question only |
| Invite and approve | Yes | No | No |
| Remove members, revoke links | Yes | No | No |
| Export everything | Yes | No | No |
| Delete own recording | Yes | Yes | By asking the keeper |

Add a **co-keeper** at launch, so memories don’t depend on one account.

## Core journeys

**Create a family.** Sign in with Google, confirm you are 18 or older, pick a language, a name and a photo, then name the family.

**Invite a member.** The keeper shares a private link such as `/join/sharma-parivar#<random-token>`. The name is decoration and the token is the secret. It expires in 7 days and can be revoked. Save the token before the Google redirect, or it gets lost. The keeper approves each request before the person sees anything.

**Elder answers.** A link opens one page with no sign-up: hear the question, give consent, record, listen back, send. The link covers one question and expires. The answer waits for the keeper’s approval, in case the link was forwarded.

**Daily reading.** Open Today, read or listen, tap Done, see the ring fill. Then optionally ask the family about that verse.

**Backup.** The keeper taps Export, signs in again, and gets a download when it is ready. Members are told an export happened.

## UI and UX

Follow Material 3 guidance, with three bottom tabs: **Today, Family, Me**.

| Screen | Main button | Also shows |
| --- | --- | --- |
| Today | Done | Verse, meaning, example, Listen, progress ring |
| Verses | Open chapter | 18 chapters, progress per chapter |
| Family | Ask about a verse | Memory cards: face, name, verse, play |
| Me | Set daily target | Streak, coins, profile, language, privacy |
| Elder page | Record | Play question, large status text |

### Theme: saffron and peacock blue

| Token | Light | Dark |
| --- | --- | --- |
| Primary (saffron) | #9A4600 | #FFB68B |
| Primary container | #FFDBC8 | #753400 |
| Secondary (peacock) | #00677D | #5DD5F9 |
| Surface | #FFF8F5 | #19120D |
| Text | #221A15 | #F0DFD6 |

Check the values in Material Theme Builder and test contrast.

**Components:** Google’s Material Web library is in maintenance mode, so use React with MUI and apply these colours and rounded shapes. MUI follows Material 2 by default, so this is Material 3 styling, not a full implementation.

**For every age:** 16 px minimum text with a size setting, 48 px touch targets, labels beside icons, Noto fonts for Odia and Devanagari, audio on every verse and question, one main action per screen.

### Making it feel smooth

- Cache the app shell and verse text on the phone, so reading works offline.
- Update the screen on tap and sync in the background.
- Generate verse audio once per language and reuse it.
- Show skeletons while loading, never a blank page.
- Run transcription in the background. The audio plays before the text is ready.

**Targets:** main content in under 2.5 s, taps respond in under 200 ms, layout shift under 0.1, normal API calls under 500 ms for 95% of requests. Free servers that sleep will miss these on the first visit.

## Architecture

```text
React PWA (Cloudflare Pages)
  |-- Google sign-in ---------> Supabase Auth
  |-- signed upload/download -> Supabase Storage (private)
  '-- HTTPS + token ----------> FastAPI (Render)
                                  |--> Supabase Postgres (data + job queue)
                                  '<-- Razorpay webhook
Python worker + ffmpeg --claims jobs--> Postgres
  |--> Saaras, Translate, Bulbul
  '--> playback copies and ZIP exports in Storage
```

This is one small service plus one worker, not microservices. It borrows from Google’s public reliability practices: stateless services, safe retries, measurable targets and tested backups.

| Layer | Choice |
| --- | --- |
| Frontend | React, Vite, vite-plugin-pwa, MUI |
| Backend | FastAPI, Pydantic, psycopg 3 |
| Auth, database, files | Supabase |
| Jobs | Postgres table with `FOR UPDATE SKIP LOCKED` |
| CI | GitHub Actions |

## Database

```sql
create table profiles (
  id uuid primary key,
  display_name text not null,
  avatar_kind text not null default 'preset'
    check (avatar_kind in ('preset','photo')),
  avatar_path text,
  language text not null default 'en',
  daily_target int not null default 3 check (daily_target between 1 and 50),
  timezone text not null default 'Asia/Kolkata',
  adult_confirmed_at timestamptz
);
create table families (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  created_by uuid not null references profiles(id),
  created_at timestamptz default now()
);
create table memberships (
  family_id uuid references families(id) on delete cascade,
  user_id uuid references profiles(id) on delete cascade,
  role text not null check (role in ('keeper','member')),
  status text not null check (status in ('pending','active','removed')),
  primary key (family_id, user_id)
);
create table verses (
  id int primary key generated always as identity,
  chapter int not null, verse int not null,
  sanskrit text not null, iast text,
  meaning_en text not null, meaning_hi text,
  unique (chapter, verse)
);
create table verse_content (
  verse_id int references verses(id),
  lang text, example text, audio_path text,
  reviewed boolean not null default false,
  primary key (verse_id, lang)
);
create table questions (
  id uuid primary key default gen_random_uuid(),
  family_id uuid not null references families(id) on delete cascade,
  verse_id int not null references verses(id),
  asked_by uuid references profiles(id) on delete set null,
  body text not null,
  unique (id, family_id)
);
create table invites (
  id uuid primary key default gen_random_uuid(),
  family_id uuid not null references families(id) on delete cascade,
  question_id uuid,
  kind text not null check (kind in ('member','elder')),
  token_hash text not null unique,
  uses int not null default 0, max_uses int not null default 1,
  expires_at timestamptz not null, revoked_at timestamptz,
  foreign key (question_id, family_id) references questions(id, family_id)
);
create table answers (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null,
  family_id uuid not null,
  speaker_name text not null,
  speaker_id uuid references profiles(id) on delete set null,
  original_path text not null, playback_path text,
  sha256 text, duration_s int,
  transcript text, translation text, lang text,
  status text not null default 'pending',
  consent_at timestamptz not null,
  created_at timestamptz default now(),
  deleted_at timestamptz,
  foreign key (question_id, family_id)
    references questions(id, family_id) on delete cascade
);
create table reads (
  user_id uuid references profiles(id) on delete cascade,
  verse_id int references verses(id),
  read_on date not null,
  primary key (user_id, verse_id, read_on)
);
create table coin_ledger (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  delta int not null, reason_key text not null,
  unique (user_id, reason_key)
);
create table jobs (
  id uuid primary key default gen_random_uuid(),
  kind text not null, ref_id uuid not null,
  status text not null default 'queued',
  attempts int not null default 0, locked_at timestamptz, error text,
  unique (kind, ref_id)
);
create table audit_log (
  id bigserial primary key,
  family_id uuid, actor_id uuid, action text not null,
  at timestamptz default now()
);
create index on memberships (user_id);
create index on answers (family_id, created_at desc);
create index on reads (user_id, read_on);
create index on jobs (status);
```

Enable Row Level Security on every table with no public policies, so the browser key reads nothing.

## API and access check

| Method | Path |
| --- | --- |
| GET, PATCH | `/me` |
| GET | `/verses`, `/verses/{id}` |
| POST | `/reads` |
| POST, GET | `/families`, `/families/{id}/memories` |
| POST, DELETE | `/families/{id}/invites` |
| POST | `/join` |
| POST, DELETE | `/families/{id}/members/{user}` |
| POST | `/families/{id}/questions`, `/answers` |
| POST | `/elder/session`, `/elder/answer` |
| POST | `/families/{id}/exports` |

Backend access to the database bypasses Row Level Security, so every family route needs this check:

```python
from uuid import UUID
from fastapi import Depends, HTTPException

def require(*roles):
    def check(family_id: UUID, user=Depends(current_user)):
        with pool.connection() as db:
            row = db.execute(
                "select role from memberships where family_id=%s "
                "and user_id=%s and status='active'",
                (family_id, user)).fetchone()
        if not row or row[0] not in roles:
            raise HTTPException(404, "Not found")
        return user
    return check

# @router.get("/families/{family_id}/memories")
# def memories(family_id: UUID, user=Depends(require("keeper", "member"))): ...
```

## Never lose a recording

1. Record with `MediaRecorder`, using a format the browser supports.
2. Save it on the phone (IndexedDB) before uploading.
3. Upload with a signed URL and retry until the server confirms.
4. Keep the original file untouched and store its checksum.
5. The worker makes an M4A playback copy, then transcribes and translates.
6. Delete the phone copy only after the server confirms.

Saaras accepts 30 seconds per instant request, so use its Batch API for answers. Cap recordings at 5 minutes. Test on an Android phone and an iPhone, opening the link from WhatsApp.

## Sarvam use

| Product | Job | When |
| --- | --- | --- |
| Saaras Batch | Elder audio to text | After upload |
| Sarvam Translate | Meanings and transcripts | Ahead of time, or once per answer |
| Bulbul | Read verses and questions | Generate once, store |
| Sarvam 105B | Draft everyday examples | Offline, then human review |

On pay-as-you-go, limits per minute are 20 for batch transcription calls, 60 for translation, 60 for Sarvam 105B and 150 for speech. They are shared across your whole account, so queue the work and back off on 429 errors.

The AI never writes verses or speaks as Krishna.

**Verse data:** the `anki38/gita-verses-dataset` repository on GitHub has all 700 verses. Read its licence file, give credit, and check a sample of the meanings.

## Security and privacy

- [ ] Google sign-in, short-lived tokens, checked on every private route
- [ ] Membership checked in FastAPI; test with an outsider account
- [ ] Invite tokens random, stored hashed, expiring and revocable
- [ ] Private buckets; download links expire in minutes
- [ ] Photos re-encoded to strip location data; 5 MB limit
- [ ] Audio checked with ffprobe for type, size and length
- [ ] Rate limits on join, elder and upload routes
- [ ] Secrets never in the repository; secret scanning on
- [ ] No tokens or transcripts in logs
- [ ] Consent says who can hear and export, and that Sarvam processes the audio
- [ ] Delete recording, leave family and delete account all work
- [ ] 18+ accounts until parental consent is built

No system is hack-proof. This list closes common holes.

## Family export

```text
GharKiGita_<family>_<date>/
  index.html            opens offline and plays everything
  manifest.json         names, dates, verses, checksums
  chapter-02/
    verse-047/
      2026-12-28_Dadi.m4a
      2026-12-28_Dadi.original.webm
      2026-12-28_Dadi.txt
```

Clean names before using them as file paths. The link expires in 24 hours. Tell the keeper the ZIP is not encrypted, so it should be stored somewhere private. They can upload it to any cloud. Direct Google Drive backup comes later.

## Coins and money

- 10 coins the first time a verse is marked done; 50 for each 7-day streak.
- The server awards coins, never the phone. Cap daily earnings.
- Coins have no cash value and cannot be transferred.

| Plan | Price (untested) | Includes |
| --- | --- | --- |
| Free | ₹0 | All verses, one family, limited storage, export |
| Family Plus | ₹99 a month or ₹799 a year | More members and storage |
| Book | Priced per copy, later | Printed family Gita |

Never put verses or export behind payment. Use Razorpay test mode for the hackathon.

## Operations and reliability

| Topic | Plan |
| --- | --- |
| Environments | local, then production; separate keys |
| CI | lint, tests and build on every pull request |
| Deploy | automatic from `main`; roll back to the previous release |
| Monitoring | error tracking, uptime check on `/health`, queue age |
| Targets | 99.5% uptime; no confirmed recording ever lost |
| Backup | database dump and audio copy; practise a restore |
| Incidents | write what broke, why, and the fix |

**Free tier warnings:** Supabase Free has 1 GB of file storage, about 1,000 minutes of audio if you keep two copies at about 64 kbps. It has no automatic backups and pauses after a week of inactivity. Move to a paid plan before real families depend on it.

Never save database dumps or family audio as artifacts or files in your public repository.

## Android later

Wrap the same PWA as a Trusted Web Activity (PWABuilder or Bubblewrap). Before publishing, check Google Play’s current testing and billing rules, since digital purchases inside a Play app may need Play Billing.

## Build calendar

| Date | Build | Done when | Post about |
| --- | --- | --- | --- |
| 25 | Repo, Supabase, Google login, import verses, one Bulbul call | Committed and pushed | The problem |
| 26 | Today, chapters, target, coins, installable PWA | A verse can be marked done on a phone | First screen |
| 27 | Family, invite, approve, preset avatars | Two accounts share a family | Invite flow |
| 28 | Elder record, transcript, translation, deploy | An elder answers on their own phone | A consented clip |
| 29 | ZIP export, security tests, README, video | Submitted by evening | Demo |

**If late, cut in this order:** payments, coins, camera avatars, export, translation. Keep the loop of ask, record, save and play.

## Demo, 90 seconds

1. A student reads a verse about worrying over results.
2. She asks her grandmother about it with one link.
3. Her grandmother answers in her own language.
4. The answer appears under that verse, with a transcript.
5. The keeper exports it: the family owns its memory.

## Start tonight

```bash
mkdir ghar-ki-gita && cd ghar-ki-gita && git init -b main
npm create vite@latest web -- --template react
python -m venv .venv && source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install "fastapi[standard]" "psycopg[binary,pool]" "pyjwt[crypto]" sarvamai
pip freeze > requirements.txt
printf ".env\n.venv/\nnode_modules/\ndist/\n" > .gitignore
git add . && git commit -m "chore: project skeleton"
```

Then create the public repository on GitHub, push, and run one Sarvam call from the quickstart.
