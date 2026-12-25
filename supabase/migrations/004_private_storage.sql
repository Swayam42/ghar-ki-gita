-- Private buckets. The browser never reads these with the anon key.
-- FastAPI uses the service role and issues short-lived signed URLs after membership checks.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values
  ('verse-audio', 'verse-audio', false, 10485760, array['audio/mpeg', 'audio/mp4', 'audio/webm', 'audio/ogg', 'audio/wav']),
  ('family-audio', 'family-audio', false, 26214400, array['audio/mpeg', 'audio/mp4', 'audio/webm', 'audio/ogg', 'audio/wav', 'application/octet-stream']),
  ('exports', 'exports', false, 524288000, array['application/zip', 'application/octet-stream'])
on conflict (id) do update
set public = false;
