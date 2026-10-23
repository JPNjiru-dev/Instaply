-- Explicit API privileges for projects with automatic table exposure disabled.
-- Trusted API access matches the existing service_client contract; RLS remains on.
grant all on all tables in schema public to service_role;

-- Onboarding reads its own profile and manages its own resume metadata.
-- RLS from 0001 enforces ownership; no browser profile/plan/credit writes.
revoke all on public.profiles, public.resumes, public.credit_ledger,
  public.applications from anon, authenticated;
grant select on public.profiles, public.resumes to authenticated;
grant insert (user_id, label, storage_path, file_name, file_size_bytes, is_primary)
  on public.resumes to authenticated;
grant update (is_primary) on public.resumes to authenticated;
