# Local agent quickstart

Use a source checkout with Python 3.11+. The local agent and the optional hosted
API are separate deployment paths; no hosted account is required for local mode.

## Install

```bash
git clone https://github.com/JPNjiru-dev/Instaply.git
cd Instaply
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[agent]"
python -m playwright install chromium
cd agent
python setup.py
python setup.py profile --resume /path/to/resume.pdf
python setup.py doctor
```

Omit `--resume` for manual profile entry. The setup wizard may offer to install
Ollama and download a model. Allow time and disk space for those downloads.
Review the generated `config/.env`, `data/profile.json` and `data/master-resume.json`.
Confirm identity, work authorization, sponsorship and screening answers yourself.
Do not accept inferred personal details without checking them.

For optional JobSpy discovery, install `.[discovery]` from the repository root.
PDF/DOCX document rendering uses the `agent` extra. Browser installation is a
separate Playwright step. If doctor fails, resolve its reported errors first.

## First run and review

From `agent/`, start `python run.py` in the foreground. This performs real discovery
and model calls. Use Ctrl-C to stop it. Do not start scheduling until you have
reviewed the results of a foreground run.

To prepare at most one eligible application and inspect its pending review:

```bash
python apply_now.py --max 1 --min-score 0.75
python review_applications.py list
```

Review the screenshot, employer URL, attached documents and screening answers.
The following commands record an approval and then attempt real submission:

```bash
python review_applications.py approve <review_id>
python review_applications.py submit-approved <review_id>
```

To reject a draft instead:

```bash
python review_applications.py deny <review_id>
```

Approval can enable an automated final submission. CAPTCHA or form changes can
still require manual action. Check the employer confirmation rather than assuming
an attempt succeeded. See [the agent notes](agent/README.md) for additional options.

## Scheduling

After a successful manual run, inspect the scheduler script before installing it:

```bash
# macOS / Linux, from agent/
bash scripts/setup-scheduler.sh
# Windows PowerShell, from agent/
.\scripts\setup-scheduler.ps1
```

Use each script's help and status/remove options to manage the schedule. Scheduling
runs discovery in the background and consumes local resources and provider quotas.

## Data and troubleshooting

The default database is `agent/data/jobs.db`; `DATABASE_PATH` can override it.
Relative database paths resolve from `agent/`. Profile files live in `agent/data/`.
Keep data, browser sessions, screenshots and credentials out of commits and issues.
See [SECURITY.md](SECURITY.md) for the deployment and privacy boundaries.

When reporting a failure, include OS, Python version, commit SHA and redacted
error output. Use an example job URL only if it is public and contains no tokens.
