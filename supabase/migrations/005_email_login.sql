-- Local email login fields. Production sign-in stays Google through Supabase Auth.
-- Email is unique when present. Password hashes never leave the server.

alter table profiles add column if not exists email text;
alter table profiles add column if not exists password_hash text;

create unique index if not exists profiles_email_idx
  on profiles (email)
  where email is not null;
