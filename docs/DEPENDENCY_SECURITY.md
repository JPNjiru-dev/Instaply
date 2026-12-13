# Dependency security follow-up

Reviewed 2026-12-14. GitHub reported 211 open default-branch dependency alerts:
14 critical, 98 high, 86 moderate and 13 low. Alerts can describe multiple
advisories for a single package; this is not a count of independently exploitable
runtime paths. The findings concentrated in the two web dependency graphs and
three worker pins.

This follow-up is based on staging PR #9. Merge order is the staging baseline,
then this security follow-up; onboarding PR #10 is independent. No production
service, database or account settings are changed by this branch.

## Changes

- Upgrade both web apps to Next.js 16.5.1 and React 19.3.1.
- Align ESLint's Next config and replace the removed `next lint` command.
- Refresh workspace dependencies within their declared compatible ranges.
- Upgrade pdfjs-dist to the patched 6.2 line and bundle its matching worker from
  the installed package on the application's own origin.
- Update worker lxml, python-dotenv and pytest pins to patched versions; align
  pytest-asyncio with the newer pytest runtime.
- Add scheduled npm dependency maintenance for both lockfiles and a CI
  production-audit/build job for the larger workspace web app.

## Verification

Local full dependency audits, including development dependencies, report zero
known findings for both web apps. The smaller frontend uses a targeted override
for typography's selector parser within the compatible 6.x line (6.1.5+),
addressing GHSA-rj75-hqrm-r3gf without downgrading typography.
Both production builds pass with dummy configuration; the smaller web app also
passes lint. The larger frontend now passes ESLint with zero errors and zero warnings;
CI enforces this alongside its audit/build. Hosted checks must verify the clean lockfile installs, builds,
worker regression suite and existing staging checks before review completion.

Audit results describe these resolved dependency graphs at review time, not a
security guarantee. Default-branch alerts remain open until fixes land and GitHub
rescans them. Development-only dependency findings and framework deprecation
warnings must be recorded separately; they are not hidden by production audits.
No authenticated Supabase workflow, live email, billing, application submission or
untrusted PDF upload has been exercised by these build checks.
