# Instaply project checkpoint — 2026-10-22

## Repository and preservation

- Repository: `D:\Instapply\Instaply`.
- Branch: `feature/nvidia-nim-resume-analysis`.
- Starting HEAD: `6e775685937b1a70528b5f856e4e66ffbdf27d18`.
- Reviewed work is now packaged in the scoped local commits listed in the
  publication sections below. No branch switch was performed; publication
  subsequently succeeded as recorded in the latest section.
- Existing untracked `docker-compose.yml` was preserved.
- The real root `.env` was not opened or edited. Its local Git exclusion remains
  `.git/info/exclude:7:/.env`.
- Only the temporary loopback API smoke processes described below were started
  and stopped. No Docker, worker, scheduler, or existing service was managed.
  Submission settings remain default-off; verification processes explicitly
  disable submission.

## Resume migration status

Implemented and verified with mocked requests:

- Resume analysis defaults to OpenAI; explicit alternative:
  `RESUME_LLM_PROVIDER=nvidia_nim`.
- Configurable OpenAI model: `RESUME_OPENAI_MODEL=gpt-5.6-terra`.
- Both provider keys are optional at API import/startup. Missing selected
  credentials produce a controlled 503 at feature invocation.
- OpenAI retains the existing httpx Chat Completions flow with system/user
  messages, `max_completion_tokens=1024`, and `reasoning_effort=none`.
  It does not send `temperature`. NVIDIA retains its original token and
  temperature parameters.
- Existing grounding prompt, extraction fields, routes, successful response
  envelopes, and persistence format remain unchanged.
- Strict extraction validation rejects malformed output before profile writes;
  errors return sanitized 502 responses without logging provider content.
- NIM job matching was not migrated. Missing credentials fail before requests;
  discovery checks credentials before scraping.
- `.env.example` and `QUICKSTART.md` document placeholder configuration.

Official documentation was fetched again during verification:

- https://developers.openai.com/api/docs/models/gpt-5.6-terra
- https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create

The model page lists Chat Completions and reasoning effort `none`; the request
reference documents `max_completion_tokens`. No live account entitlement or
paid request was tested.

## Worker compatibility fix

The three collection errors were caused by compatibility wrappers using
`import *`, which omits underscore-prefixed helpers. The current canonical
implementations still provide `_detect_confirmation`, `_click_first_match`,
`_build_prompt`, and `_resolve_api_key`.

Explicit helper imports alone exposed eight additional failures because legacy
tests patch `worker.actions._fill_text`, while copied functions still resolve
globals in `instaply.actions`. The final correction aliases `worker.actions`
and `worker.autofill.llm` to their canonical modules through `sys.modules`.
Both paths now share helper bindings. Canonical algorithms were not changed;
existing test assertions were neither removed nor weakened.

Added `worker/tests/test_compat_imports.py` to verify that patches through either
legacy module reach its canonical implementation. Expanded the worker CI job
from the single submission-disable test file to include both action test files,
the LLM client tests, and these compatibility regressions.
Final review also added the resume parser and new provider tests to the API CI
job, closing a gap where these migration regressions were not scheduled.

## Verification environment and commands

Python 3.12.0 was used, supported by the repository's 3.11/3.12/3.13 CI matrix.
Separate dedicated environments preserve incompatible API and worker pins:

- `D:\Instapply\.venv-resume-verification`: installed with
  `python -m pip install -e ".[dev]" -r api/requirements.txt`.
- `D:\Instapply\.venv-worker-verification`: installed with
  `python -m pip install -r worker/requirements.txt`.

An initial sandboxed API installation failed with Windows socket error 10013
and a hatchling download error. The authorized network retry succeeded.
Both environments subsequently passed `pip check`.

Local verification tooling outside the repository:
`D:\Instapply\verification-resume\run_checks.py` and `sitecustomize.py`.
The runner uses an empty working directory, dummy credentials, disabled dotenv
loading, an audit guard against opening `.env`, and blocked outbound HTTP
transports. Windows asyncio's internal loopback socket pair is permitted.
Startup-test subprocesses inherit the guard via `PYTHONPATH`.

Run the verified groups from PowerShell:

```powershell
python D:/Instapply/verification-resume/run_checks.py D:/Instapply/.venv-worker-verification/Scripts/python.exe worker-ci
python D:/Instapply/verification-resume/run_checks.py D:/Instapply/.venv-resume-verification/Scripts/python.exe api
python D:/Instapply/verification-resume/run_checks.py D:/Instapply/.venv-resume-verification/Scripts/python.exe agent
D:/Instapply/.venv-resume-verification/Scripts/python.exe -m ruff check . --no-cache
git diff --check
```

## Earlier focused verification results

| Group | Result |
| --- | --- |
| Worker compatibility, confirmation, selectors, LLM client, submission-disable | 51 passed; 0 failed; 0 skipped |
| Resume/provider, parser, NIM matching, API submission safety | 37 passed; 0 failed; 0 skipped |
| Local application review gate and approved submission | 6 passed; 0 failed; 0 skipped |
| Whole-repository Ruff | Passed |
| Git whitespace check | Passed |

Final selected suites total **94 passed**. Before correction, the three worker
files had three collection errors; explicit helper re-exports alone resulted
in 8 failures and 40 passes. The final module-alias correction resolves both.

Non-blocking worker warnings remain: pytest-asyncio's unset fixture-loop scope,
the guard pre-importing anyio before pytest assertion rewriting, and deprecated
gotrue/supafunc dependencies from the declared worker dependency resolution.

## Host API startup smoke test (not Docker verification)

Executed `python D:/Instapply/verification-resume/smoke_api.py` using the
existing Python 3.12 API verification environment. The child environment was
constructed from an allowlist of OS necessities plus dummy application values;
inherited provider, database, billing, and other real credentials were not
forwarded. Dotenv loading was disabled, with an audit guard against opening
`.env`. `AUTO_SUBMIT_ENABLED=false` was explicitly set.

The real `app.main:app` was served by Uvicorn, using a child-owned socket bound
to an available port on `127.0.0.1`. External DNS and socket connections were
blocked; guards were checked without making external requests. Loopback was
allowed. Outbound HTTP transports remained disabled in the application child.

Verified final run:

- Owned Windows venv launcher PID: **13716**; API interpreter PID: **3752**.
  Its parent relationship was confirmed with a read-only Windows process query.
- Listener: `http://127.0.0.1:65048`.
- Uvicorn logged `Application startup complete`.
- The only application endpoint invoked was `GET /health`: **HTTP 200**,
  `{"ok":true,"service":"instaply-api","version":"0.1.0"}`.
- The same loaded settings object used by the entrypoint reported
  `auto_submit_enabled` as the boolean **false**.
- Shutdown was requested through the owned child's stdin control channel.
  Uvicorn logged `Application shutdown complete`; exit code **0**; the owned
  process exited and the listener port was confirmed closed. No force-kill
  or management of existing services was required.

Two preliminary harness attempts stopped their owned API processes cleanly
before health verification: one exposed the Windows venv launcher's separate
interpreter PID, and one hit sandbox denial of the parent-process query.
The corrected harness verified the parent relationship on the authorized run.
These were harness issues, not API startup failures.

Evidence and reproducible smoke harness are outside the repository:
`D:\Instapply\verification-resume\smoke_result.json` and `smoke_api.py`.

Final diff review covered all 13 changed/new project files, including the
preserved Compose file. No unintended production behavior changes or real
credentials were found in the reviewed changes; a high-confidence credential
pattern scan reported zero findings. Only placeholders/dummy credentials are
present. The real `.env` was excluded from inspection.

After closing the API CI coverage gap, the 37-test API group passed again
(`37 passed in 3.15s`), whole-repository Ruff passed, and `git diff --check`
passed. Worker and local approval results above remain applicable because
their code and tests did not change in this review.

## Full-suite release-readiness verification

This section supersedes the earlier focused-suite totals. All discovered
repository Python test directories were run separately under Windows/Python
3.12.0. No new service was started during this full-suite verification.

### Failures investigated and narrow corrections

- First full root run: 54 passed.
- First full API run: 8 failed, 46 passed. Seven imports incorrectly targeted
  nonexistent `app.tests.conftest`; one audit test targeted removed Paddle code.
  Fixed imports to the actual relative fixture module and migrated the invalid
  signature audit test to the current authenticated Razorpay payment-verification
  route, retaining 401/audit assertions and adding no-credit-write/no-provider-
  request checks.
- Patched the API auth module's imported database client binding in the fake DB
  fixture. Without this, an unknown-token test could pass on a blocked network
  error instead of actually testing an unknown token. The test now also checks
  the specific invalid/revoked/expired-token response detail.
- Second full API run: 3 failed, 51 passed. Remaining fixtures used invalid UUID
  token IDs and the obsolete profile field `phone_e164`. Corrected dummy IDs and
  field expectations to the existing UUID/`phone` API schemas; no application
  schema or validation was relaxed. Final API run: 54 passed.
- First full worker run: 1 collection error, from an import of nonexistent
  `worker.tests.test_rules`. Moved the existing root test's PROFILE value into
  `worker/tests/profile_fixture.py` and imported it from both suites. An AST
  comparison confirms the dummy candidate data is identical to the original.
  Final worker run: 96 passed.
- No production application or submission logic changed in these routine fixes.

### Environments and exact commands

A third dedicated environment was added for the root suite, avoiding extra API
packages masking undeclared root dependencies. Existing environments were kept.

```powershell
python -m venv D:/Instapply/.venv-root-verification
D:/Instapply/.venv-root-verification/Scripts/python.exe -m pip install --disable-pip-version-check --quiet --progress-bar off -e '.[dev]'
python D:/Instapply/verification-resume/run_checks.py D:/Instapply/.venv-root-verification/Scripts/python.exe root-all
python D:/Instapply/verification-resume/run_checks.py D:/Instapply/.venv-resume-verification/Scripts/python.exe api-all
python D:/Instapply/verification-resume/run_checks.py D:/Instapply/.venv-worker-verification/Scripts/python.exe worker-all
D:/Instapply/.venv-root-verification/Scripts/python.exe -m pip check
D:/Instapply/.venv-resume-verification/Scripts/python.exe -m pip check
D:/Instapply/.venv-worker-verification/Scripts/python.exe -m pip check
D:/Instapply/.venv-root-verification/Scripts/python.exe -m ruff check . --no-cache
git diff --check
```

The three runner groups invoke pytest on `tests`, `api/tests`, and `worker/tests`
respectively, using the repository pytest configuration with the cache provider
disabled. Test subprocesses retain dummy-only credentials and disabled
submission/dotenv loading. The external guard additionally blocks external DNS
and both httpx/httpx2 outbound transports; loopback remains permitted for
Windows asyncio internals. No real `.env` was opened.

| Final full-suite/check result | Evidence |
| --- | --- |
| Root, root-only declared dev environment | 54 passed in 6.03s |
| Entire API suite | 54 passed in 8.00s |
| Entire worker suite, declared worker pins | 96 passed, 5 warnings in 9.79s |
| Total | **204 passed, 0 failed, 0 skipped; no collection errors** |
| All three environments: pip check | No broken requirements found |
| Whole-repository Ruff | All checks passed |
| Git whitespace check | Passed |
| CI YAML validation | Valid; API and worker commands target complete directories |
| Python 3.11 syntax compatibility | AST parsing passed for 133 source files |
| Final changed/new-file credential-pattern scan | 21 files; 0 findings; `.env` excluded |

`.github/workflows/ci.yml` now runs the complete API and worker suites instead of
selected files. The API CI environment installs the declared root/dev package
plus API requirements, matching local verification and supporting the existing
API/worker hash-parity tests. Worker pins remain isolated. CONTRIBUTING.md now
explains that plain pytest selects only the root suite and documents each
additional environment/command.

The only workflow present is `ci.yml`: root tests, Ruff, worker tests, and API
tests. There are no configured CI build/type-check/frontend/deployment jobs to
replicate. No additional Python tests were found outside the three test
directories; the MCP skeleton has no dedicated test suite.

### Outstanding release verification

- Root matrix: only Windows/Python 3.12 ran locally. Ubuntu/macOS and
  Python 3.11/3.13 runtime executions remain outstanding; the syntax check is
  not a replacement for those runtime matrix cells.
- API and worker CI jobs target Ubuntu; their local Windows success does not
  establish Linux behavior. Hosted GitHub Actions has not been run.
- Docker builds, images, existing container restart policies, and container
  runtime health require Docker verification, which remains explicitly deferred.
- Live provider entitlement, external auth/storage/payment integrations, and
  deployment health require credentials or hosted infrastructure. They were
  not exercised and must not be inferred from mocked tests or the host smoke.
- The current worker dependency and pytest deprecation warnings remain
  non-blocking; no constraints or assertions were weakened to remove them.

## Remaining limits

- No remaining local Python test, lint, or dependency-consistency blocker.
  Hosted CI and the unexecuted OS/runtime matrix remain outstanding.
- Existing 4,000-character resume-analysis input truncation remains. Type
  validation does not prove extracted claims against source evidence.
- Real provider credentials, live model access, Docker image builds and
  runtime/container restart policies, and deployed API health remain unverified.
  Successful host startup does not establish any Docker or deployment result.
- Other legacy compatibility wrappers were not changed or comprehensively
  audited. This correction covers the two modules implicated by these tests.

## Final diff review, Docker preparation, and local PR draft

Reviewed the complete tracked diff against HEAD plus the new test/fixture and
documentation files. Existing changed test assertion counts were preserved or
increased (audit 12→13, auth 8→9, NIM request 5→5, rate limits 3→3, resume NIM
request 5→9, root rules 57→57, low-risk rules 25→25). The retired Paddle test
was replaced by the equivalent bad-signature audit test on the current Razorpay
route, including assertions against provider requests and credit writes.
No test skips, safety-default changes, pytest settings, or lint relaxations
were introduced. CI selection expands to both complete service test directories.
Line/branch coverage percentages were not measured.

One narrowly justified production correction was found during this review:
the resume contract permits `summary=null`, but NIM job matching sliced that
value as a string before entering its request-error handler. It now treats an
unknown summary as empty text without inventing facts. Added a mocked regression
in `api/tests/test_auto_apply_nvidia_nim.py`. The entire affected API suite was
rerun: **55 passed in 6.28s**. Root 54 and worker 96 remain applicable because
their implementation/test dependencies were unchanged by this API-only fix.
Current suite total is therefore **205 passed, 0 failed, 0 skipped**.
Whole-repository Ruff and `git diff --check` passed again.

### Docker engine isolation: blocked, engine not started

Fresh read-only commands:

```powershell
docker context show
docker context ls --format '{{.Name}}'
docker version --format '{{.Client.Version}} {{if .Server}}{{.Server.Version}}{{end}}'
docker container ls -a --format '{{.ID}} {{.Names}} {{.Status}}'
wsl --list --verbose
where.exe dockerd
```

Results: active context `desktop-linux`; available contexts `default` and
`desktop-linux`; Docker client 29.6.1; only listed WSL distribution
`docker-desktop`, stopped, version 2; no standalone dockerd on PATH.
Both engine queries failed with:

```text
failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
```

Existing containers and restart policies remain unknown. No genuinely separate
daemon/storage is established; starting Desktop could restart existing
containers. A context/project name only routes/groups resources and does not
prevent engine-level restart behavior. The Desktop engine was left stopped.
No Docker reset, container/volume deletion, WSL start, or daemon startup occurred.

### Docker smoke assets: prepared and offline-validated, not executed

New `tools/docker-smoke/` files:

- `compose.yaml`: only API, dummy environment, no restart policy, worker,
  scheduler, dependencies, mounts, volumes, or published ports. Runtime
  `network_mode: none`; healthcheck uses in-container loopback. Startup disables
  Pydantic dotenv loading before the real API import and asserts/logs the loaded
  submission flag is false. The filesystem is read-only with dropped capabilities.
- `empty.env`: an explicitly selected empty Compose env file, preventing default
  root `.env` loading.
- `prepare_context.py`: stages the actual root Dockerfile, API requirements,
  and current API Python source into a new temporary context; SHA-256 manifest
  verifies the 17 source files. It never copies the real `.env`, existing
  Compose file, agent data, resumes, or unrelated local files.
- `README.md`: gated procedure using a verified independent daemon and unique
  project name, health/setting evidence, and cleanup restricted to that project's
  generated resources. Build downloads are distinct from runtime network denial.

Completed preparation commands:

```powershell
$smokeStage = python tools/docker-smoke/prepare_context.py
python D:/Instapply/verification-resume/validate_docker_preparation.py $smokeStage
```

The validator ran Docker Compose's `config --format json` with an explicit empty
env file and a fresh Docker client configuration containing only the installed
CLI plugin directory, so it did not load real Docker credentials. It validated
the Compose schema, disabled submission, runtime network none, absence of
restart/mounts/ports/dependencies, staged current-source hashes, and syntax of
the startup/healthcheck Python snippets. No daemon connection was required.

Final staged directory:
`C:\Users\ADMINI~1\AppData\Local\Temp\instaply-api-smoke-g8iu82wo`.
Preparation evidence:
`D:\Instapply\verification-resume\docker_preparation_result.json`.

**Not executed:** Docker build, image creation, container start, container health,
in-container loaded submission flag, and runtime cleanup verification. No Docker
resources were created, so no Docker resources needed cleanup. Prepared local
contexts are retained with their manifests. The earlier successful host smoke
remains host-only evidence.

`PR_DESCRIPTION.md` is a local review draft covering the migration, test repairs,
CI breadth, exact suite results, host smoke, prepared-only Docker check, and
unresolved release checks. At that preparation stage, no PR was published,
commit created, or push performed; subsequent local commits are recorded below.
Existing `.env`, its Git exclusion, and the root untracked Compose file remain
preserved. The remaining release checks are independent Docker runtime
verification, hosted CI/OS/Python matrix execution, and credential-backed
integration/deployment health.

## Local commit packaging and publication blocker

Current branch remains `feature/nvidia-nim-resume-analysis`. The fetch and push
remote is `https://github.com/JPNjiru-dev/Instaply.git`.

Explicitly staged and created these local commits:

| Commit | Scope |
| --- | --- |
| `febb81d42b1c2d5ac8950334679b07cd3df5b69c` | OpenAI resume migration, strict extraction, NIM credential/null-summary guards, mocked regressions, example configuration and quickstart |
| `8fc9de36b1a7d9700117fcbe3c84baf0cb728ed4` | Worker compatibility bindings, shared test fixture, justified API test repairs, complete API/worker CI, contributor test instructions |
| `b8b5ae0e4e31590fc17744954ca076fe754db995` | Prepared-only isolated Docker smoke assets and local PR description |
| `95c8ac129e4b34d2d29dd64059de4ea5a068cd93` | Checkpoint recording the original access blocker and scoped commits |
| `6baa766243fb897a697671e029f40218987a91fc` | Published draft PR and initial hosted CI evidence; subsequently all 12 hosted checks passed on this revision |

This checkpoint is recorded in a subsequent documentation commit. Its own hash
cannot be embedded in its committed contents; obtain it with `git rev-parse HEAD`
and `git log -4 --format="%H %s"` after packaging.

No pre-existing staged changes were present. Every commit used an explicit file
list. Root `.env`, all verification environments outside the repository, and the
existing untracked root `docker-compose.yml` were excluded. No unrelated files
were staged or discarded. Local commit hooks and core.hooksPath were not set.

### Publication safety inspection

The only available workflow is `.github/workflows/ci.yml`. Push events select
`main` only; pull requests to `main` run the Python matrix, Ruff, complete worker
tests, and complete API tests. It has no deployment commands, protected
environment execution, production-secret references, submission jobs, or
workflow_run/pull_request_target trigger. The expanded service test directories
remain verification-only. No workflow was dispatched manually.

Remote base-branch workflow inspection could not be completed because access
failed. The exact attempted command was:

```powershell
git -c credential.interactive=never fetch origin
```

It failed with exit code 1:

```text
remote: Repository not found.
fatal: repository 'https://github.com/JPNjiru-dev/Instaply.git/' not found
```

This establishes a remote repository-access blocker, not whether the repository
is absent, private, or inaccessible to the currently configured Git identity.
No credentials were printed or extracted. GitHub CLI is also unavailable on the
current PATH. No push was attempted after the failed preflight; no draft PR was
created/updated, and no PR URL is available. Hosted checks were not triggered or
monitored, so hosted CI results remain **not run**.

The prior 205 passing local tests remain applicable: packaging changed no
application code. Whole-repository Ruff and Git whitespace checks passed again.
Publication can resume only after target-repository access is available and the
remote workflow/base-branch state can be verified. Do not infer publication or
hosted CI success from local commits.

Docker remains blocked independently: Desktop's engine is stopped, existing
container restart policies are unknown, and separate daemon/storage isolation
has not been established. No Docker build or service startup, paid API request,
live submission, merge, deployment, or force-push occurred.

## GitHub publication restored and hosted CI evidence

GitHub CLI at `C:\Program Files\GitHub CLI\gh.exe` verified authenticated
account `JPNjiru-dev` and ADMIN access to `JPNjiru-dev/Instaply`. Git's old
credential-helper path still failed with interactive prompting disabled.
Fetch and push succeeded with a temporary per-command helper pointing to
`gh.exe auth git-credential`, clearing the helper list for that command only.
No credentials were extracted/printed; no account, stored credential, remote,
or global credential configuration was changed.

Fetched origin without touching the working tree. The feature branch had four
local-only commits and zero remote-only commits. Inspected the actual
`origin/main` workflow and the feature workflow: only verification jobs, no
deployment/submission steps or production-secret references. The only normal
enabled workflow was CI; GitHub's managed Dependabot workflow was also listed.
No deployment workflow was triggered.

The existing open PR #8 targeted main from the same feature branch. Converted it
to **draft**, pushed the reviewed branch without force, and updated its title
and body using `PR_DESCRIPTION.md`:

https://github.com/JPNjiru-dev/Instaply/pull/8

All four full commit SHAs in the packaging table were published. No source
correction was needed for hosted test failures.

### Initial published-code CI run

- Run: https://github.com/JPNjiru-dev/Instaply/actions/runs/39839050053
- Head: `95c8ac129e4b34d2d29dd64059de4ea5a068cd93`.
- Event: pull_request; aggregate status: **completed**, conclusion: **success**.
- Root matrix logs: **54 passed** in each of nine Ubuntu/macOS/Windows ×
  Python 3.11/3.12/3.13 jobs.
- API (Ubuntu): **55 passed in 2.25s**.
- Worker (Ubuntu): **96 passed, 4 warnings in 1.21s**.
- Ruff: **success**.
- Individual check records: **11 successful, 1 still in progress** when sampled.
  The Ubuntu/Python 3.12 job (`120034921293`) had all steps, including Complete
  job, marked completed/success and logged **54 passed in 1.48s**, but its job and
  check-run records still had null conclusion/completed_at. The PR rollup
  therefore remained UNSTABLE at that instant. Do not describe this snapshot as
  all checks green despite the successful aggregate workflow/test logs.

Commands used to inspect/monitor evidence:

```powershell
& 'C:/Program Files/GitHub CLI/gh.exe' run watch 39839050053 --repo JPNjiru-dev/Instaply --interval 20 --exit-status
& 'C:/Program Files/GitHub CLI/gh.exe' pr checks 8 --repo JPNjiru-dev/Instaply --json name,state,bucket,link
& 'C:/Program Files/GitHub CLI/gh.exe' api repos/JPNjiru-dev/Instaply/actions/jobs/120034921293
```

Only metadata and pytest result lines were retained from hosted logs; no raw
credential values were exposed. A machine-readable snapshot is saved outside
the repository at
`D:\Instapply\verification-resume\hosted-ci-39839050053.json`.

This documentation update is published separately and its new CI run is
monitored after pushing; the PR's Checks tab is the source for the latest head.
Docker's independent-engine/restart-policy blocker remains unresolved. The
successful host smoke and hosted Python tests do not establish Docker build or
container health. The real `.env` and untracked root Compose file are preserved;
Docker remains stopped and live submission stays disabled. No merge or deploy
was performed.

## All-green hosted verification (supersedes prior blockers)

Verified head: **`6baa766243fb897a697671e029f40218987a91fc`**.
Draft PR: https://github.com/JPNjiru-dev/Instaply/pull/8
Run: https://github.com/JPNjiru-dev/Instaply/actions/runs/39839848691

Aggregate workflow: **completed/success**. All **12 individual checks** are
**completed/success**; PR merge-state metadata is CLEAN and `isDraft=true`.
The earlier pending-check discrepancy is superseded by this clean run.

| Hosted job | Actual result |
| --- | --- |
| Ubuntu, Python 3.11 | 54 passed in 1.49s |
| Ubuntu, Python 3.12 | 54 passed in 0.95s |
| Ubuntu, Python 3.13 | 54 passed in 1.85s |
| macOS, Python 3.11 | 54 passed in 0.82s |
| macOS, Python 3.12 | 54 passed in 0.83s |
| macOS, Python 3.13 | 54 passed in 1.17s |
| Windows, Python 3.11 | 54 passed in 6.82s |
| Windows, Python 3.12 | 54 passed in 7.96s |
| Windows, Python 3.13 | 54 passed in 6.49s |
| API, Ubuntu Python 3.12 | 55 passed in 1.65s |
| Worker, Ubuntu Python 3.12 | 96 passed, 4 warnings in 0.85s |
| Ruff | Passed |

That is 637 pytest executions including repeated matrix cells, covering the
205 distinct suite tests; zero failed or skipped. Non-blocking runner/action
deprecation and worker dependency warnings did not require relaxing checks.
No hosted source correction or test weakening was needed.

Evidence commands:

```powershell
& 'C:/Program Files/GitHub CLI/gh.exe' run watch 39839848691 --repo JPNjiru-dev/Instaply --interval 20 --exit-status
python D:/Instapply/verification-resume/record_hosted_ci.py 39839848691
& 'C:/Program Files/GitHub CLI/gh.exe' pr checks 8 --repo JPNjiru-dev/Instaply --json name,state,bucket
& 'C:/Program Files/GitHub CLI/gh.exe' pr view 8 --repo JPNjiru-dev/Instaply --json url,isDraft,headRefOid,mergeStateStatus
```

Filtered evidence snapshot:
`D:\Instapply\verification-resume\hosted-ci-39839848691.json`.
The source/compatibility/test/CI commits and full SHAs are in the publication
table; a final documentation-only successor records this verified snapshot.
Its hash is obtained from `git rev-parse HEAD`, and its automatically triggered
CI is monitored after pushing. Its contents cannot embed their own commit hash.

Remaining release blockers are **Docker engine isolation/build/runtime checks**
and **live provider/external integration/deployment verification**. Hosted
Python/OS verification and GitHub authentication/publication are no longer
blocked. No merge, deploy, Docker startup, real application credential use,
paid request, or enabling of live submission occurred. The root `.env` remains
ignored and untouched; `docker-compose.yml` remains untracked and preserved.

### Final documentation head: hosted infrastructure pending

Published HEAD: `65e646c09833cb4ed4408ee1802feb00b213e80a`.
Draft PR: https://github.com/JPNjiru-dev/Instaply/pull/8.
Current run: https://github.com/JPNjiru-dev/Instaply/actions/runs/39840839323.
Read-only `gh run view ... --json status,conclusion,jobs` verified eight jobs
completed successfully: API, worker, lint, three Ubuntu matrix jobs, and Windows
Python 3.11/3.12. Three macOS matrix jobs remain queued with no steps. Windows
Python 3.13 has every step completed successfully (including pytest and Complete
job), but GitHub still reports the job in progress. No failing checks were
reported. Current-head CI is therefore incomplete due to hosted runner/status
infrastructure; the preceding documentation head's 12/12 successful run above
must not be represented as current-head completion.

This final status note is retained locally to avoid triggering another CI run
solely to document the pending run. Branch and origin matched (0 ahead/0 behind)
before this note. The untracked Compose file and ignored real .env are preserved.
No code fixes, Docker startup, submission, merge, or deployment occurred.

### Hosted isolated API Docker smoke (PR #8)

Published head: `4f0b51b84c4e853718a99511667da17d85334178`.
PR: https://github.com/JPNjiru-dev/Instaply/pull/8 (draft).
Run: https://github.com/JPNjiru-dev/Instaply/actions/runs/39843469258.
The earlier local pending-status note above is preserved as historical evidence.
The preceding run 39840839323 ultimately reported failure/cancelled macOS jobs;
its Windows 3.13 job ultimately passed. No queued jobs were manually rerun.

Added a verification-only Ubuntu job using the existing isolated Compose and
allowlisted context stager, plus verify_runtime.py to assert actual Docker
isolation. No production code, assertions, existing tests, or safety controls
were weakened. Only workflow, smoke verifier/README, and PR description were
committed. The existing untracked root Compose and real .env were untouched.

Validation commands/results:
- `.venv-resume-verification/Scripts/python.exe verification-resume/validate_hosted_smoke.py`
  (paths relative to D:/Instapply): CI YAML parsed; valid runtime accepted and
  six unsafe variants rejected; offline Compose validated; all 17 staged files
  matched source; no real dotenv file included. Root verification Python lacked
  PyYAML; the existing API environment supplied it without installing packages.
- Same API interpreter + `verification-resume/validate_smoke_bash.py`: every
  new shell step passed Git Bash `-n` syntax validation.
- `.venv-root-verification/Scripts/ruff.exe check .`: passed repository-wide.
- `git diff --cached --check`, `git diff HEAD^ HEAD --check`: passed.
- `gh run view 39843469258 --repo JPNjiru-dev/Instaply --json status,conclusion,jobs`
  and `gh pr checks 8 ... --json name,state,bucket`: 12 successful checks,
  one queued macOS Python 3.11 job with no runner assigned or steps; no failures.
  No rerun was requested. Current-head CI is not yet fully complete.

Hosted completed suite summaries: API 55 passed in 1.45s; worker 96 passed,
4 warnings in 0.87s. Root 54 passed in each completed cell: Ubuntu Python 3.11
1.57s / 3.12 2.25s / 3.13 5.16s; Windows 3.11 8.93s / 3.12 8.31s / 3.13 5.41s.
macOS Python 3.12/3.13 checks also succeeded. Lint succeeded.

Docker job 120050438443 completed successfully on its independent hosted runner:
- 19:50:18 UTC: API image built from current allowlisted source.
- 19:50:24 UTC: container healthy; actual inspection: network none, restart no,
  mounts 0, published_ports 0, read-only root filesystem true.
- Startup marker: `SMOKE_CONFIGURATION {"auto_submit_enabled": false}`.
- Internal health probe: HTTP 200, exact body
  `{"ok": true, "service": "instaply-api", "version": "0.1.0"}`.
- 19:50:25 UTC: smoke container and generated image removed; cleanup asserted
  `SMOKE_CLEANUP containers=0 images=0`. The cleanup step uses always(), including
  failure paths. No worker/scheduler, real .env, real keys, mounts, or host ports.
- Build downloads allowed; runtime network_mode none. No paid/model/submission
  endpoint invoked. Local Docker stayed stopped; its restart-policy blocker
  remains relevant only to local Desktop, not this independent hosted runner.

Safe evidence captured outside the repository in
D:/Instapply/verification-resume/hosted-docker-39843469258.txt.
Current results are also in the draft PR body. These post-run documentation
updates remain local to avoid replacing the verified source head with another
CI-triggering documentation revision. Remaining release checks: pending macOS
runner/current-head completion, live provider entitlement, external integrations,
and deployed health. No merge or deployment occurred.

### Final hosted outcome: all 13 checks passed (supersedes pending status)

Run 39843469258 is completed/success on published head
`4f0b51b84c4e853718a99511667da17d85334178`. All 13 checks passed: nine
OS/Python matrix jobs, API, worker, lint, and isolated API Docker smoke.
The queued macOS Python 3.11 job received a runner and passed without a rerun.
Exact additional macOS summaries: Python 3.11 54 passed in 0.64s; 3.12 54 passed
in 0.97s; 3.13 54 passed in 0.97s. Total: 637 passing test executions including
matrix repeats, 205 distinct suite tests, zero failed or skipped. Docker health,
effective submission false, isolation, and cleanup evidence above is verified.
Metadata and pytest summaries saved by
`python D:/Instapply/verification-resume/record_hosted_ci.py 39843469258` to
D:/Instapply/verification-resume/hosted-ci-39843469258.json.

PR #8 remains draft. Final PR body updated from PR_DESCRIPTION.md. Result-only
checkpoint/PR-description changes remain unstaged locally; the pending note is
preserved. The published branch is synchronized with origin. Remaining release
checks are live provider entitlement, external integrations, and deployed health.
Local Desktop remains stopped with its preexisting restart-risk blocker; hosted
Docker build/runtime verification is now complete. No real .env read, secret
use, paid requests, live submission, merge, or deployment occurred.

### Publishing the verification record

Rechecked PR #8: draft, merge state CLEAN, no reviews or requested changes,
and all 13 current-head checks successful on 4f0b51b84c4e853718a99511667da17d85334178.
The previously local pending note remains intact as historical evidence.
Only this checkpoint and PR_DESCRIPTION.md are being committed to make the
verified Docker and test evidence available to reviewers. No application,
workflow, smoke, or test code changes are included in this documentation commit.
Its successor CI will be monitored separately; the results above refer to the
explicit verified source SHA, not automatically to a future documentation SHA.
Remaining live integration/deployed health checks require capabilities outside
the current authorization. No merge, deployment, paid API, local Docker startup,
or enabled submission is authorized or performed.
