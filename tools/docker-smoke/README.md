# Isolated API container smoke preparation

**Local procedure: do not start Docker Desktop to run this check.**
The existing Desktop daemon's containers/restart policies are unknown while it
is stopped. Project names, Compose profiles, contexts, and `network_mode: none`
do not prevent unrelated containers restarting when that daemon starts.
First establish a genuinely separate daemon with separate storage (for example,
a disposable VM). A newly named context pointing at Desktop is not isolation.

The standalone configuration uses the existing root Dockerfile/current API
source, staged by `prepare_context.py` into a new temporary directory. Only the
Dockerfile, API requirements, and `api/app/**/*.py` are copied; the context never
contains `.env`, tests, resumes, agent data, or other local files. A SHA-256
manifest records the staged source. It does not load or modify the existing
root Compose file. Never add real credentials or secret build args.
No worker, scheduler, dependencies, mounts, ports, volumes, or restart policy
are declared. Docker's default restart policy is `no`.

At runtime `network_mode: none` provides only the container's loopback
interface. Probe `/health` from inside the container; no host port is exposed.
This does not block package/image downloads during the build, which needs
access to base images, apt, and pip repositories. Runtime and build isolation
are different checks.

The smoke command imports the real API after disabling Pydantic dotenv loading,
asserts the loaded submission flag is false, and prints only that boolean.
The healthcheck checks the real `/health` status and exact body. It never calls
submission, scraping, cron, payment, or model endpoints.

## Prepared PowerShell procedure (not yet run)

Use a new PowerShell process with an allowlisted environment containing only
OS necessities and the isolated daemon's nonsecret context name. Do not forward
real provider keys, Docker host overrides, proxies, or application secrets.
Always use both explicit `--context` and `--env-file`; do not omit either.

```powershell
# Replace only after the daemon's independent storage/isolation is verified.
$smokeContext = 'REPLACE-WITH-VERIFIED-ISOLATED-CONTEXT'
$smokeProject = 'instaply-api-smoke-' + [guid]::NewGuid().ToString('N')
$smokeFile = 'D:/Instapply/Instaply/tools/docker-smoke/compose.yaml'
$smokeEnv = 'D:/Instapply/Instaply/tools/docker-smoke/empty.env'
$env:INSTAPLY_SMOKE_CONTEXT = python D:/Instapply/Instaply/tools/docker-smoke/prepare_context.py

# Read-only preflight: confirm this is the intended independent daemon.
docker --context $smokeContext info
docker --context $smokeContext container ls -a
docker --context $smokeContext compose --env-file $smokeEnv -f $smokeFile -p $smokeProject config

# Only after that preflight, build current source and start just this API.
try {
    docker --context $smokeContext compose --env-file $smokeEnv -f $smokeFile -p $smokeProject build api
    if ($LASTEXITCODE -ne 0) { throw 'Smoke image build failed' }
    docker --context $smokeContext compose --env-file $smokeEnv -f $smokeFile -p $smokeProject up -d --no-deps --wait api
    if ($LASTEXITCODE -ne 0) { throw 'Smoke API did not become healthy' }
    docker --context $smokeContext compose --env-file $smokeEnv -f $smokeFile -p $smokeProject logs --no-color api
    $smokeContainer = docker --context $smokeContext compose --env-file $smokeEnv -f $smokeFile -p $smokeProject ps -q api
    docker --context $smokeContext inspect --format '{{.State.Health.Status}} {{.HostConfig.NetworkMode}} {{.HostConfig.RestartPolicy.Name}}' $smokeContainer
    # Require: healthy, none, no; log marker auto_submit_enabled=false.
} finally {
    # Unique project only; no volumes exist. Never use prune or reset commands.
    docker --context $smokeContext compose --env-file $smokeEnv -f $smokeFile -p $smokeProject down --rmi local
}
```

After execution, verify this unique project's containers are absent and its
generated image is removed. Never remove shared base images or unrelated
containers, networks, or volumes. Record actual IDs, health output, loaded flag,
and cleanup evidence in the project checkpoint; preparation is not verification.
Retain the staged context/manifest with the evidence, or remove only that
verified newly created temporary directory after review.

## Hosted verification

The `isolated API Docker smoke` job in `.github/workflows/ci.yml` runs this
configuration on a fresh GitHub-hosted Ubuntu runner, independent of local
Docker Desktop storage. It builds the allowlisted source, starts only the API,
checks health inside the container, verifies the loaded submission flag from
the startup assertion/marker, and checks Docker's actual network, restart,
read-only filesystem, port, and mount settings. Cleanup runs with `always()`
and verifies no project containers or images remain, including after failure.
No repository/application secrets are passed. Build downloads are permitted;
the running API has no outbound network. Actual outcomes belong in the PR and
checkpoint; workflow preparation alone is not successful Docker verification.
