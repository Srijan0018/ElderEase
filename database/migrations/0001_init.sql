-- ElderEase AI — initial PostgreSQL / Supabase schema.
--
-- Mirrors services/backend/app/db/schema.sql (SQLite) with the same column
-- names so the Pydantic/TypeScript contracts do not change.
--
-- Security model:
--   * RLS is enabled on every user-owned table.
--   * Each policy compares the row's user_id with auth.uid() (Supabase Auth).
--   * The backend uses the service-role key only on the server; it is never
--     shipped to the web app or extension.
--
-- Apply with: supabase db push   (or psql -f database/migrations/0001_init.sql)

create extension if not exists "pgcrypto";

-- --------------------------------------------------------------------------
-- Helper: keep updated_at truthful.
-- --------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- --------------------------------------------------------------------------
-- Users (mirrors auth.users for app-level profile information)
-- --------------------------------------------------------------------------
create table if not exists public.users (
  id uuid primary key references auth.users (id) on delete cascade,
  email text not null unique,
  password_hash text,
  full_name text not null default '',
  preferred_language text not null default 'en' check (preferred_language in ('kn', 'en', 'hi')),
  auth_provider text not null default 'supabase' check (auth_provider in ('local', 'supabase', 'demo')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

drop trigger if exists users_updated_at on public.users;
create trigger users_updated_at before update on public.users
  for each row execute function public.set_updated_at();

alter table public.users enable row level security;

drop policy if exists "users read own profile" on public.users;
create policy "users read own profile"
  on public.users for select
  using (auth.uid() = id);

drop policy if exists "users update own profile" on public.users;
create policy "users update own profile"
  on public.users for update
  using (auth.uid() = id)
  with check (auth.uid() = id);

-- --------------------------------------------------------------------------
-- Preferences
-- --------------------------------------------------------------------------
create table if not exists public.preferences (
  user_id uuid primary key references public.users (id) on delete cascade,
  language text not null default 'en' check (language in ('kn', 'en', 'hi')),
  speech_rate numeric(3, 2) not null default 0.95 check (speech_rate between 0.5 and 1.5),
  voice_name text,
  tts_enabled boolean not null default true,
  font_scale text not null default 'normal' check (font_scale in ('normal', 'large', 'xlarge')),
  high_contrast boolean not null default false,
  reduce_motion boolean not null default false,
  updated_at timestamptz not null default now()
);

drop trigger if exists preferences_updated_at on public.preferences;
create trigger preferences_updated_at before update on public.preferences
  for each row execute function public.set_updated_at();

alter table public.preferences enable row level security;

drop policy if exists "preferences are owned by the user" on public.preferences;
create policy "preferences are owned by the user"
  on public.preferences for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- --------------------------------------------------------------------------
-- Saved facts (only user-confirmed values may be reused by the assistant)
-- --------------------------------------------------------------------------
create table if not exists public.facts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users (id) on delete cascade,
  field_key text not null check (field_key ~ '^[a-z0-9_]+$'),
  label text not null,
  value text not null check (char_length(value) between 1 and 500),
  language text check (language in ('kn', 'en', 'hi')),
  status text not null default 'unverified'
    check (status in ('unverified', 'user_confirmed', 'document_extracted', 'document_confirmed', 'rejected')),
  source text not null default 'user_input'
    check (source in ('user_input', 'user_speech', 'document_ocr', 'demo_seed')),
  sensitive boolean not null default false,
  last_confirmed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_facts_user_key on public.facts (user_id, field_key);
create index if not exists idx_facts_user_status on public.facts (user_id, status);

drop trigger if exists facts_updated_at on public.facts;
create trigger facts_updated_at before update on public.facts
  for each row execute function public.set_updated_at();

alter table public.facts enable row level security;

drop policy if exists "facts are owned by the user" on public.facts;
create policy "facts are owned by the user"
  on public.facts for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- --------------------------------------------------------------------------
-- Documents (metadata only; bytes live in a private storage bucket)
-- --------------------------------------------------------------------------
create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users (id) on delete cascade,
  filename text not null,
  mime_type text not null check (mime_type in ('image/jpeg', 'image/png', 'application/pdf')),
  size_bytes bigint not null check (size_bytes > 0),
  doc_type text not null default 'other',
  storage_path text not null,
  ocr_status text not null default 'not_run'
    check (ocr_status in ('not_run', 'completed', 'failed')),
  ocr_provider text,
  created_at timestamptz not null default now()
);

create index if not exists idx_documents_user on public.documents (user_id);
alter table public.documents enable row level security;

drop policy if exists "documents are owned by the user" on public.documents;
create policy "documents are owned by the user"
  on public.documents for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- --------------------------------------------------------------------------
-- Voice tasks (state machine records; no raw audio is stored)
-- --------------------------------------------------------------------------
create table if not exists public.tasks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users (id) on delete cascade,
  state text not null default 'idle',
  language text not null default 'en' check (language in ('kn', 'en', 'hi')),
  transcript text,
  intent text,
  page_url text,
  page_title text,
  proposals_json jsonb not null default '[]'::jsonb,
  missing_json jsonb not null default '[]'::jsonb,
  result_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_tasks_user on public.tasks (user_id, created_at desc);

drop trigger if exists tasks_updated_at on public.tasks;
create trigger tasks_updated_at before update on public.tasks
  for each row execute function public.set_updated_at();

alter table public.tasks enable row level security;

drop policy if exists "tasks are owned by the user" on public.tasks;
create policy "tasks are owned by the user"
  on public.tasks for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- --------------------------------------------------------------------------
-- Activity log (redacted summaries only)
-- --------------------------------------------------------------------------
create table if not exists public.activity (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users (id) on delete cascade,
  kind text not null,
  summary text not null,
  detail_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_activity_user on public.activity (user_id, created_at desc);
alter table public.activity enable row level security;

drop policy if exists "activity is owned by the user" on public.activity;
create policy "activity is owned by the user"
  on public.activity for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- --------------------------------------------------------------------------
-- Provision app profile + preferences whenever Supabase creates a user.
-- --------------------------------------------------------------------------
create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.users (id, email, full_name, preferred_language, auth_provider)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(new.raw_user_meta_data ->> 'full_name', ''),
    case
      when new.raw_user_meta_data ->> 'preferred_language' in ('kn', 'en', 'hi')
        then new.raw_user_meta_data ->> 'preferred_language'
      else 'en'
    end,
    'supabase'
  )
  on conflict (id) do nothing;

  insert into public.preferences (user_id, language)
  values (
    new.id,
    case
      when new.raw_user_meta_data ->> 'preferred_language' in ('kn', 'en', 'hi')
        then new.raw_user_meta_data ->> 'preferred_language'
      else 'en'
    end
  )
  on conflict (user_id) do nothing;

  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_auth_user();
