-- ElderEase AI — least-privilege hardening for shared deployments.
--
-- 1. Force RLS even for table owners (prevents accidental bypass via a
--    non-superuser role that happens to own the table).
-- 2. Revoke direct table access from the anonymous role.
-- 3. Keep the service-role key out of all client code (documented in SECURITY.md).

alter table public.users force row level security;
alter table public.preferences force row level security;
alter table public.facts force row level security;
alter table public.documents force row level security;
alter table public.tasks force row level security;
alter table public.activity force row level security;

revoke all on public.users, public.preferences, public.facts, public.documents,
  public.tasks, public.activity from anon;

grant select, insert, update, delete on public.preferences, public.facts,
  public.documents, public.tasks, public.activity to authenticated;

-- Profile rows are created by the auth trigger; users may read and update their
-- own row but never insert arbitrary users or change their id.
grant select, update on public.users to authenticated;

-- Facts: only user-confirmed or document-confirmed values may be reused when
-- filling a form. This view makes the rule explicit for auditing.
create or replace view public.reusable_facts as
select id, user_id, field_key, label, value, language, status, source, updated_at
from public.facts
where status in ('user_confirmed', 'document_confirmed');

alter view public.reusable_facts set (security_invoker = true);
