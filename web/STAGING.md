# Free staging frontend

This is a staging preview, not a paid or live submission service. Use a Render
**Static Site** (Free), Node 24, root directory `web`, build command
`npm ci --ignore-scripts --no-audit --no-fund && npm run build`, publish directory
`out`, and disable automatic deployment. No frontend Node server is needed.

Build settings (replace placeholders through hosting settings, not source):

```text
NEXT_OUTPUT=export
NEXT_PUBLIC_STAGING_PREVIEW=true
NEXT_TELEMETRY_DISABLED=1
NEXT_PUBLIC_API_BASE=https://<staging-api>.onrender.com
NEXT_PUBLIC_SUPABASE_URL=https://<staging-project>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<staging-public-key>
```

Only the public Supabase key belongs in frontend settings. The service-role key
must remain server-only. In the API, configure `CORS_ALLOWED_ORIGINS` as a JSON
array containing only the actual staging frontend HTTPS origin, preserve
`AUTO_SUBMIT_ENABLED=false`, `AUTH_SKIP_JWT_VERIFY=false`, and leave provider,
payment and cron keys unset. Configure the exact frontend auth redirect origin
in Supabase. No wildcard origins or JWT-verification bypass.

The staging banner is build-time controlled; billing controls are disabled in
preview builds. The server submission switch remains the authoritative gate.
The default API fallback is localhost, avoiding accidental production requests.
Standalone output remains available for the Dockerfile; Node 24 and a lockfile
install are used there too. Build concurrency is one worker to reduce memory
pressure on small hosts.

Verification commands: `npm ci --ignore-scripts --no-audit --no-fund`,
`npm ls --all`, `npm run lint`, `npm audit --omit=dev --audit-level=low`,
`npm run build`, then build again with `NEXT_OUTPUT=export`. CI uses dummy
configuration, no real dotenv file or provider credentials, and checks both
outputs. Static build checks do not prove authenticated Supabase integration.

## Historical audit snapshot

This records the earlier staging verification. See
[the dependency follow-up](../docs/DEPENDENCY_SECURITY.md) for newer versions and results.

The local production audit after upgrading Next 14.2.15 to 16.4.2 and React
18.3.1 to 19.3.1 reports zero vulnerabilities. The full development audit reports
7 high and 3 moderate findings, propagated through CSS/glob/lint tooling.
`braces` has no patched release; selector-parser is fixed in 7.1.6, outside
some current tool dependencies' ranges. Do not force incompatible overrides or
disable lint to conceal these findings. Build inputs must remain trusted repo
sources; the static site does not run these parsers against user input.

- https://github.com/advisories/GHSA-vfj7-8cjw-p6xm
- https://github.com/advisories/GHSA-rj75-hqrm-r3gf
- https://nextjs.org/docs/app/guides/upgrading/version-16

ESLint 10 produced incompatible peers locally; the compatible ESLint 9 line
emits a vendor deprecation warning. Local Windows npm also reported extraneous
optional WASM packages despite clean install/prune. These are recorded failures,
not a clean full-tree result; hosted Linux must pass the full dependency-tree
check before deployment.

Supabase's built-in email sender is for team-address testing and currently
limited to two emails per hour. General-user signup requires separately
configured SMTP; this is not a public signup launch.
https://supabase.com/docs/guides/auth/auth-smtp
https://supabase.com/docs/guides/auth/rate-limits
