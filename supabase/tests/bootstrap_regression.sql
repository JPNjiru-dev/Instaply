-- Run only against a disposable database after ALL migrations. Rolled back.
begin;
do $$
declare
  u uuid := '10000000-0000-0000-0000-000000000001';
  j uuid := '20000000-0000-0000-0000-000000000001';
  a uuid := '30000000-0000-0000-0000-000000000001';
  balance_before integer;
  result text;
  signature text;
  denied boolean := false;
begin
  perform set_config('request.jwt.claim.sub', '', true);
  -- Check effective access, including inherited PUBLIC privileges.
  foreach signature in array array[
    'public.mint_invite_codes(integer,text,integer,integer,timestamp with time zone)',
    'public.resolve_mcp_token(text)',
    'public.increment_search_count(uuid)',
    'public.consume_credit(uuid,uuid)',
    'public.apply_paddle_topup(text,text,uuid,text,integer,integer,jsonb)'
  ] loop
    if has_function_privilege('anon', signature, 'EXECUTE')
       or has_function_privilege('authenticated', signature, 'EXECUTE') then
      raise exception 'Privileged RPC exposed: %', signature;
    end if;
    if not has_function_privilege('service_role', signature, 'EXECUTE') then
      raise exception 'Service role cannot execute %', signature;
    end if;
  end loop;

  insert into auth.users (id, email) values (u, 'bootstrap-test@example.invalid');
  insert into public.jobs (id, source, external_id, company_slug, company_name, title, apply_url)
  values (j, 'manual', 'bootstrap-test', 'test', 'Test', 'Test', 'https://example.invalid');
  insert into public.applications (id, user_id, job_id, status) values (a, u, j, 'queued');
  balance_before := public.get_credit_balance(u);
  result := public.consume_credit(u, a);
  if result <> 'not_submitted' or public.get_credit_balance(u) <> balance_before then
    raise exception 'Queued application charged';
  end if;
  -- Exactly one credit left: old RPC inserts once, then trigger fails/charges again.
  insert into public.credit_ledger (user_id, delta, reason)
  values (u, 1 - balance_before, 'manual_adjustment');
  update public.applications set status = 'submitted' where id = a;
  result := public.consume_credit(u, a);
  if result <> 'ok' or public.get_credit_balance(u) <> 0 then
    raise exception 'Confirmation must charge exactly once';
  end if;
  if (select count(*) from public.credit_ledger where application_id = a) <> 1 then
    raise exception 'Duplicate confirmation ledger entry';
  end if;
  if public.consume_credit(u, a) <> 'already_confirmed' then
    raise exception 'Confirmation not idempotent';
  end if;

  insert into public.jobs (id, source, external_id, company_slug, company_name, title, apply_url)
  values ('20000000-0000-0000-0000-000000000002', 'manual', 'bootstrap-test-2', 'test', 'Test', 'Test', 'https://example.invalid');
  insert into public.applications (user_id, job_id, status)
  values (u, '20000000-0000-0000-0000-000000000002', 'submitted') returning id into a;
  if public.consume_credit(u, a) <> 'insufficient_credits'
     or (select status from public.applications where id = a) <> 'submitted' then
    raise exception 'Zero-balance guard failed';
  end if;

  -- Exercise latest invite RPC: catches stale field names in composite records.
  -- A missing authenticated identity must fail closed, including SQL NULL.
  begin
    perform public.redeem_invite_code('TESTONLY', u);
  exception when raise_exception then
    if sqlerrm like 'unauthorized:%' then denied := true; else raise; end if;
  end;
  if not denied then raise exception 'Missing identity bypassed authorization'; end if;
  perform set_config('request.jwt.claim.sub', u::text, true);
  insert into public.invite_codes (code, label, max_uses, grant_credits)
  values ('TESTONLY', 'disposable regression', 1, 2);
  if (public.redeem_invite_code('TESTONLY', u)->>'ok')::boolean is not true then
    raise exception 'Invite redemption failed';
  end if;
  if (select uses from public.invite_codes where code = 'TESTONLY') <> 1
     or public.get_credit_balance(u) <> 2 then
    raise exception 'Invite counter or credit grant incorrect';
  end if;
  if public.redeem_invite_code('TESTONLY', u)->>'reason' <> 'exhausted' then
    raise exception 'Invite max-uses guard failed';
  end if;

  insert into auth.users (id, email)
  values ('10000000-0000-0000-0000-000000000002', 'other-test@example.invalid');
  set local role authenticated;
  if (select count(*) from public.profiles) <> 1 then
    raise exception 'Profile RLS leaked another user';
  end if;
  insert into public.resumes (user_id, storage_path, file_name, is_primary)
  values (u, u::text || '/dummy.pdf', 'dummy.pdf', true);
  update public.resumes set is_primary = false where user_id = u;
  if (select count(*) from public.resumes) <> 1 then
    raise exception 'Onboarding resume privileges failed';
  end if;
  denied := false;
  begin
    insert into public.resumes (user_id, storage_path, file_name)
    values ('10000000-0000-0000-0000-000000000002', 'other/dummy.pdf', 'dummy.pdf');
  exception when insufficient_privilege then denied := true;
  end;
  if not denied then raise exception 'Cross-user resume write allowed'; end if;
  denied := false;
  begin
    update public.profiles set plan = 'pro' where id = u;
  exception when insufficient_privilege then denied := true;
  end;
  if not denied then raise exception 'Browser plan escalation allowed'; end if;
  if has_table_privilege('authenticated', 'public.credit_ledger', 'INSERT')
     or has_table_privilege('authenticated', 'public.applications', 'UPDATE') then
    raise exception 'Browser can write credits or application state';
  end if;
  reset role;
  raise notice 'BOOTSTRAP_REGRESSION_PASS';
end;
$$;
rollback;
