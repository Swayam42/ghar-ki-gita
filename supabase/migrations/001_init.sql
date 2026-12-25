-- Production schema for Supabase Postgres.
-- Enable RLS with no public policies so the browser key reads nothing.

create table if not exists profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null,
  avatar_kind text not null default 'preset'
    check (avatar_kind in ('preset', 'photo')),
  avatar_preset text not null default 'lotus',
  avatar_path text,
  language text not null default 'en',
  daily_target int not null default 3 check (daily_target between 1 and 50),
  timezone text not null default 'Asia/Kolkata',
  adult_confirmed_at timestamptz,
  login_code_hash text,
  created_at timestamptz not null default now()
);

create table if not exists families (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null unique,
  created_by uuid not null references profiles(id),
  join_code_hash text,
  join_code_sealed text,
  created_at timestamptz not null default now()
);

create table if not exists memberships (
  family_id uuid not null references families(id) on delete cascade,
  user_id uuid not null references profiles(id) on delete cascade,
  role text not null check (role in ('keeper', 'member')),
  status text not null check (status in ('pending', 'active', 'removed')),
  created_at timestamptz not null default now(),
  primary key (family_id, user_id)
);

create table if not exists chapters (
  chapter int primary key,
  name_sanskrit text not null,
  name_english text not null,
  name_hindi text,
  verse_count int not null,
  summary text
);

create table if not exists verses (
  id int primary key generated always as identity,
  chapter int not null,
  verse int not null,
  speaker text,
  sanskrit text not null,
  iast text,
  meaning_en text not null,
  meaning_hi text,
  unique (chapter, verse)
);

create table if not exists verse_content (
  verse_id int not null references verses(id) on delete cascade,
  lang text not null,
  example text,
  audio_path text,
  reviewed boolean not null default false,
  primary key (verse_id, lang)
);

create table if not exists questions (
  id uuid primary key default gen_random_uuid(),
  family_id uuid not null references families(id) on delete cascade,
  verse_id int not null references verses(id),
  asked_by uuid references profiles(id) on delete set null,
  body text not null,
  audio_path text,
  created_at timestamptz not null default now(),
  unique (id, family_id)
);

create table if not exists invites (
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

create table if not exists answers (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null,
  family_id uuid not null,
  speaker_name text not null,
  speaker_id uuid references profiles(id) on delete set null,
  original_path text not null,
  playback_path text,
  content_type text,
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

create table if not exists reads (
  user_id uuid not null references profiles(id) on delete cascade,
  verse_id int not null references verses(id),
  read_on date not null,
  primary key (user_id, verse_id, read_on)
);

create table if not exists jobs (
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

create table if not exists exports (
  id uuid primary key default gen_random_uuid(),
  family_id uuid not null references families(id) on delete cascade,
  requested_by uuid not null references profiles(id),
  status text not null default 'queued',
  zip_path text,
  expires_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists audit_log (
  id bigserial primary key,
  family_id uuid,
  actor_id uuid,
  action text not null,
  at timestamptz not null default now()
);

create index if not exists memberships_user_id_idx on memberships (user_id);
create index if not exists answers_family_created_idx on answers (family_id, created_at desc);
create index if not exists reads_user_read_on_idx on reads (user_id, read_on);
create index if not exists jobs_status_idx on jobs (status);

alter table profiles enable row level security;
alter table families enable row level security;
alter table memberships enable row level security;
alter table chapters enable row level security;
alter table verses enable row level security;
alter table verse_content enable row level security;
alter table questions enable row level security;
alter table invites enable row level security;
alter table answers enable row level security;
alter table reads enable row level security;
alter table jobs enable row level security;
alter table exports enable row level security;
alter table audit_log enable row level security;
