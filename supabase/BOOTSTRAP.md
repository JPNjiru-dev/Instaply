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

Local PostgreSQL 18 verification attempted on 2026-10-23 could not execute:
sandboxed process exited 3221226505; outside the sandbox PostgreSQL rejected
the administrator account. No server/listener/service was started. Regression
SQL is **prepared, not passed**. A single-user test with lightweight auth/storage
stubs is not a replacement for testing actual Supabase auth/storage and RLS.

Further gates: explicitly audit browser table grants with automatic exposure
disabled; test cross-user RLS and storage isolation; verify signup/JWT behavior;
resolve the frontend dependency audit; configure staging-only URLs/CORS and
credentials through secure hosting settings. Keep auto-submission disabled,
workers/schedulers absent, billing unconfigured, and model keys unset.

Privilege rationale: PostgreSQL grants function execution to PUBLIC by default.
See https://www.postgresql.org/docs/current/sql-createfunction.html and
https://supabase.com/docs/guides/database/functions . Restricting client access
must revoke explicit client grants as well as PUBLIC privileges.
