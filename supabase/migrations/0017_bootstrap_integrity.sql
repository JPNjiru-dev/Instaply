-- Additive repair; apply after every preceding migration in one transaction.
-- Keep the existing confirmation trigger as the sole credit deduction path.
-- Preserve RPC envelopes and all submitted-status/balance/idempotency guards.
CREATE OR REPLACE FUNCTION public.consume_credit(
  p_user_id        UUID,
  p_application_id UUID
)
RETURNS TEXT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
  v_current_status TEXT;
  v_balance        INTEGER;
BEGIN
  -- Lock the application row to prevent races
  SELECT status INTO v_current_status
    FROM public.applications
   WHERE id = p_application_id AND user_id = p_user_id
   FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Application % not found for user %', p_application_id, p_user_id;
  END IF;

  -- Idempotency: already confirmed → skip silently
  IF v_current_status = 'confirmed' THEN
    RETURN 'already_confirmed';
  END IF;

  -- GUARD: Only allow credit consumption from 'submitted' status.
  -- This prevents premature deduction from 'queued', 'in_progress',
  -- 'failed', or 'needs_review' states.
  IF v_current_status <> 'submitted' THEN
    RETURN 'not_submitted';
  END IF;

  -- Credit gate
  v_balance := public.get_credit_balance(p_user_id);
  IF v_balance <= 0 THEN
    RETURN 'insufficient_credits';
  END IF;

  -- applications_confirm_decrement is the sole ledger writer.
  -- Mark confirmed with timestamp
  UPDATE public.applications
     SET status       = 'confirmed',
         confirmed_at = NOW()
   WHERE id = p_application_id;

  RETURN 'ok';
END;
$$;

-- Only the service role (workers) may call this. Never the anon key.
REVOKE ALL ON FUNCTION public.consume_credit(UUID, UUID) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.consume_credit(UUID, UUID) TO service_role;

create or replace function public.redeem_invite_code(p_code text, p_user_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_row   public.invite_codes%rowtype;
  v_count integer;
begin
  -- Confused-deputy guard: a caller can only redeem for themselves.
  if p_user_id is null or p_user_id is distinct from auth.uid() then
    raise exception 'unauthorized: p_user_id must equal auth.uid()';
  end if;

  select * into v_row from public.invite_codes
  where code = upper(trim(p_code))
  for update;

  if not found then
    return jsonb_build_object('ok', false, 'reason', 'unknown_code');
  end if;
  if v_row.expires_at is not null and v_row.expires_at < now() then
    return jsonb_build_object('ok', false, 'reason', 'expired');
  end if;
  if v_row.max_uses is not null and v_row.uses >= v_row.max_uses then
    return jsonb_build_object('ok', false, 'reason', 'exhausted');
  end if;

  -- Has this user already redeemed this code?
  select count(*) into v_count from public.invite_redemptions
  where code = v_row.code and user_id = p_user_id;
  if v_count > 0 then
    return jsonb_build_object('ok', false, 'reason', 'already_redeemed');
  end if;

  insert into public.invite_redemptions (code, user_id) values (v_row.code, p_user_id);
  update public.invite_codes set uses = uses + 1 where code = v_row.code;

  if v_row.grant_credits > 0 then
    insert into public.credit_ledger (user_id, delta, reason, note)
    values (
      p_user_id,
      v_row.grant_credits,
      'invite_code',
      coalesce('Invite code: ' || v_row.label, 'Invite code redeemed')
    );
  end if;

  return jsonb_build_object('ok', true, 'credits', v_row.grant_credits);
end
$$;

revoke all on function public.redeem_invite_code(text, uuid) from public;
grant execute on function public.redeem_invite_code(text, uuid) to authenticated;

-- Service-only RPCs must revoke PUBLIC and any explicit client-role grants.
revoke all on function public.consume_credit(uuid, uuid) from public, anon, authenticated;
revoke all on function public.mint_invite_codes(integer, text, integer, integer, timestamptz) from public, anon, authenticated;
revoke all on function public.resolve_mcp_token(text) from public, anon, authenticated;
revoke all on function public.increment_search_count(uuid) from public, anon, authenticated;
revoke all on function public.apply_paddle_topup(text, text, uuid, text, integer, integer, jsonb) from public, anon, authenticated;
grant execute on function public.consume_credit(uuid, uuid) to service_role;
grant execute on function public.mint_invite_codes(integer, text, integer, integer, timestamptz) to service_role;
grant execute on function public.resolve_mcp_token(text) to service_role;
grant execute on function public.increment_search_count(uuid) to service_role;
grant execute on function public.apply_paddle_topup(text, text, uuid, text, integer, integer, jsonb) to service_role;
alter function public.mint_invite_codes(integer, text, integer, integer, timestamptz) set search_path = public, pg_temp;
alter function public.resolve_mcp_token(text) set search_path = public, pg_temp;
alter function public.increment_search_count(uuid) set search_path = public, pg_temp;
alter function public.apply_paddle_topup(text, text, uuid, text, integer, integer, jsonb) set search_path = public, pg_temp;

revoke all on function public.redeem_invite_code(text, uuid) from public, anon;
