-- Short family join codes and local return-code hashes.
-- Codes are stored hashed for lookup and sealed so only the keeper can read them again.

alter table profiles add column if not exists login_code_hash text;

alter table families add column if not exists join_code_hash text;
alter table families add column if not exists join_code_sealed text;

create unique index if not exists families_join_code_hash_idx
  on families (join_code_hash)
  where join_code_hash is not null;
