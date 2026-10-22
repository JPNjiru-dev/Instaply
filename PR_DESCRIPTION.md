# Default resume analysis to OpenAI and restore complete Python verification

Resume analysis previously required a NVIDIA key at application import and used
NIM exclusively. It now defaults to configurable OpenAI Chat Completions
(`gpt-5.6-terra`), retaining NIM as an explicit resume option. Missing provider
credentials fail with controlled errors when used, rather than blocking API
startup. NIM job matching remains on NIM and rejects missing credentials before
requests. It now accepts a nullable resume summary without crashing.

The factual resume prompt, successful response envelopes, extraction fields,
routes, and persistence format are preserved. Strict extraction validation
rejects malformed provider output before writes; provider errors are sanitized.
Submission stays default-off.

## Compatibility and test repairs

- Restore the legacy worker action/LLM module bindings so private helper imports
  and patches reach the canonical implementation; add compatibility regressions.
- Repair stale fixture imports, UUIDs, profile field names, and the retired
  Paddle audit test using the existing Razorpay invalid-signature path.
- Complete auth database mocking and assert unknown tokens are rejected for
  the expected reason, not a masked network failure.
- Move the unchanged dummy candidate profile to a shared test fixture.
- Run full API and worker directories in CI, retaining the root Python/OS
  matrix and lint checks. API CI installs the declared root/dev and API deps;
  worker pins stay isolated. No pytest/lint checks or assertions were relaxed.

## Verification completed locally

Windows, Python 3.12.0, three separate environments, dummy-only credentials,
dotenv loading disabled, outbound network/DNS and HTTP transports blocked:

| Suite/check | Result |
| --- | --- |
| Entire root `tests/` | 54 passed in 6.03s |
| Entire `api/tests/`, after nullable-summary fix | 55 passed in 6.28s |
| Entire `worker/tests/` | 96 passed, 5 warnings in 9.79s |
| Total current test coverage by suite | **205 passed, 0 failed, 0 skipped** |
| Dependency consistency | `pip check` passed in all three environments |
| Whole-repository Ruff / `git diff --check` | Passed |
| CI YAML / Python 3.11 syntax parsing | Passed |

Exact guarded commands and environment details are recorded in
`Instaply_Project_Handoff_2026-10-22.md`. Existing changed test files retain or
increase their assertion counts; line/branch coverage percentages were not
measured. The obsolete payment test was updated to the live application route,
not removed. New regressions cover provider routing, startup, error handling,
malformed extraction, response shapes, null summaries, and module compatibility.

A prior real host-only Uvicorn smoke test returned HTTP 200 from `/health`,
confirmed the loaded `auto_submit_enabled=false`, and exited cleanly with its
loopback port closed. That is not Docker/deployment evidence.

## Hosted verification

Draft PR: https://github.com/JPNjiru-dev/Instaply/pull/8

Verified revision: `6baa766243fb897a697671e029f40218987a91fc`.
[Hosted CI run 39839848691](https://github.com/JPNjiru-dev/Instaply/actions/runs/39839848691)
completed successfully with **all 12 checks passing**. Logs show 54 passing root
tests in each of the nine Ubuntu/macOS/Windows × Python 3.11/3.12/3.13 cells,
55 passing API tests, 96 passing worker tests, and passing lint. No tests failed
or were skipped. This supersedes the earlier run's inconsistent pending check
record. The PR remains a draft. The new hosted Docker smoke job is additional
verification; see current-head checks for its actual result.

## Isolated hosted Docker verification

`tools/docker-smoke/` supplies a standalone Compose file and a minimal context
stager that copies only the current root Dockerfile, API requirements, and API
Python sources. No root `.env`, existing Compose file, agent data, or resumes
are included. Runtime uses dummy credentials, disabled dotenv loading,
`AUTO_SUBMIT_ENABLED=false`, `network_mode: none`, no restart policy, no mounts,
no published ports, and no worker/scheduler. Health is checked inside the
container; startup asserts and logs only the effective submission boolean.

Compose's offline validator passed using an empty Docker client configuration
and explicit empty env file. The 17 staged source files match the current
source manifest. The new `isolated API Docker smoke` CI job builds and runs
these assets on a fresh GitHub-hosted Ubuntu runner, checks actual container
isolation and internal health, and always cleans up its own resources.

Verified head: `4f0b51b84c4e853718a99511667da17d85334178`.
[Run 39843469258](https://github.com/JPNjiru-dev/Instaply/actions/runs/39843469258)
completed successfully with **all 13 checks passing**: nine root matrix cells
(54 tests each), API (55 tests), worker (96 tests), lint, and isolated Docker
smoke. No checks were manually rerun for queued runners. This is 205 distinct
suite tests and 637 test executions including matrix repeats, with no failures
or skips.

Docker logs confirm the current API built and became healthy; the internal
probe returned HTTP 200 with `{"ok":true,"service":"instaply-api","version":"0.1.0"}`.
The loaded application reported `auto_submit_enabled=false`. Actual container
inspection confirmed network `none`, restart `no`, no mounts or published ports,
and a read-only root filesystem. Cleanup removed the smoke container and image,
then printed `SMOKE_CLEANUP containers=0 images=0`. No application credentials
or model endpoints were used. Build-time package downloads were permitted;
runtime outbound networking was disabled.

**Local Docker remains blocked:** Desktop's engine pipe is absent;
its WSL backend is stopped; no standalone dockerd is available on PATH. Existing
containers/restart policies cannot be inspected, so starting Desktop could
restart unrelated containers. No genuinely independent daemon/storage has been
established. A separate context/project name does not resolve this risk.

## Unresolved release checks

- Live provider entitlement, external integrations, and deployment health.
- Existing resume input truncation (4,000 characters) and the distinction
  between type validation and factual verification remain unchanged.

No real application credentials, paid requests, local Docker startup, or deployments
were used. The hosted runner built and ran only the smoke API. Publication
status and scoped local commits are recorded in the checkpoint. The root
`.env` and existing untracked Compose file are
preserved and are not intended for inclusion in this PR.
