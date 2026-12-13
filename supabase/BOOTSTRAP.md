# Staging bootstrap verification

Do not apply `all_migrations.sql`: it is a legacy, incomplete snapshot. The
authoritative inputs are every `migrations/*.sql` file in filename order,
including **both** `0006` files and `0017_bootstrap_integrity.sql`. Do not rename
historical migrations or use `supabase db push` until the duplicate version
prefix has a reviewed migration-history reconciliation plan.

Before deployment, run against a **disposable Supabase-compatible database**:

1. Assemble all migration files in filename order inside one `BEGIN`/`COMMIT`
   transaction. This prevents intermediate function permissions being exposed.
2. Apply with `psql -X -v ON_ERROR_STOP=1 -f <assembled-bootstrap.sql>`.
3. Run `psql -X -v ON_ERROR_STOP=1 -f supabase/tests/bootstrap_regression.sql`.
   Require `BOOTSTRAP_REGRESSION_PASS`. The test inserts dummy rows and rolls
   back; never run it on production. Credentials belong in private connection
   configuration, never command arguments, logs, source, or chat.

The regression checks effective RPC privileges, submitted-status and balance
guards, a one-credit confirmation, repeat confirmation, invite authorization,
redemption counters, and credit grants. The existing confirmation trigger is
the sole deduction writer after migration 0017; the RPC retains its response
strings and guards. Migration 0017 also corrects `times_used` to `uses` in the
latest invite RPC and restricts service-only functions explicitly.

Hosted PostgreSQL 18 verification passed on PR #9 at commit
`6c979718f5099ab790633e188042b5c8922980f5`:
https://github.com/JPNjiru-dev/Instaply/actions/runs/39909759113
All 14 checks passed. SQL emitted `BOOTSTRAP_REGRESSION_PASS` followed by
`ROLLBACK`; all 18 migrations applied transactionally in the disposable job.
Local single-user attempts remain unsuitable on this Windows host (sandbox
process failure; administrator refusal). No local listening server/service was
started. Platform stubs do not prove actual Supabase auth/storage or cross-user
RLS behavior. No schema has been applied to the staging project.

Further gates: explicitly audit browser table grants with automatic exposure
disabled; test cross-user RLS and storage isolation; verify signup/JWT behavior;
resolve the frontend dependency audit; configure staging-only URLs/CORS and
credentials through secure hosting settings. Keep auto-submission disabled,
workers/schedulers absent, billing unconfigured, and model keys unset.

Privilege rationale: PostgreSQL grants function execution to PUBLIC by default.
See https://www.postgresql.org/docs/current/sql-createfunction.html and
https://supabase.com/docs/guides/database/functions . Restricting client access
must revoke explicit client grants as well as PUBLIC privileges.
