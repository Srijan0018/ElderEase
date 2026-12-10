-- ElderEase AI — private document storage.
--
-- The bucket is PRIVATE. Files are stored under `<user_id>/<document_id>.<ext>`
-- and are only readable by the owner. The backend uses the service-role key on
-- the server and mints short-lived signed URLs for the owning user; the web app
-- and extension never receive the service-role key.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'documents',
  'documents',
  false,
  10485760, -- 10 MB, matches MAX_UPLOAD_MB default
  array['image/jpeg', 'image/png', 'application/pdf']
)
on conflict (id) do update
  set public = false,
      file_size_limit = excluded.file_size_limit,
      allowed_mime_types = excluded.allowed_mime_types;

-- Owners can list/read their own objects (first path segment = their uid).
drop policy if exists "documents read own" on storage.objects;
create policy "documents read own"
  on storage.objects for select
  using (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

drop policy if exists "documents insert own" on storage.objects;
create policy "documents insert own"
  on storage.objects for insert
  with check (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

drop policy if exists "documents update own" on storage.objects;
create policy "documents update own"
  on storage.objects for update
  using (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  )
  with check (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

drop policy if exists "documents delete own" on storage.objects;
create policy "documents delete own"
  on storage.objects for delete
  using (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

-- Note: service-role requests bypass RLS by design; keep that key server-side only.
