<div align="center">
<img src="./.github/banner.svg" alt="Instaply" width="100%" />

# Instaply

A local-first assistant for discovering jobs, preparing application drafts, and reviewing them before submission.

[![CI](https://github.com/JPNjiru-dev/Instaply/actions/workflows/ci.yml/badge.svg)](https://github.com/JPNjiru-dev/Instaply/actions/workflows/ci.yml)
[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)

[Quickstart](QUICKSTART.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Roadmap](docs/OSS_ROADMAP.md)
</div>

## Status

Instaply is an early-stage project. The source includes ATS adapters, a local agent,
and optional hosted API, web, MCP and worker components. Automated tests cover
adapter parsing, field rules and approval gates; they do not prove compatibility
with every live job form. Workday support is experimental.

The local agent runs from a source checkout. There is currently no supported
`instaply` CLI command. The setup wizard configures Ollama and a model; install
Python dependencies and the Playwright browser separately as shown below.

## Run locally

Requires Python 3.11+ and enough disk space and memory for your chosen model.
Model downloads can take substantial time; setup is not a 60-second guarantee.

```bash
git clone https://github.com/JPNjiru-dev/Instaply.git
cd Instaply
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows PowerShell instead: .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[agent]"
python -m playwright install chromium
cd agent
python setup.py
python setup.py profile --resume /path/to/your-resume.pdf
python setup.py doctor
```

Review `agent/config/.env` and your generated profile before starting `python run.py`.
The loop can contact job sources and model providers and generate application drafts.
Keep it in the foreground for the first run. Optional aggregator discovery requires
`python -m pip install -e ".[discovery]"` from the repository root.
See [the quickstart](QUICKSTART.md) for review commands and scheduling.

## What is implemented

- Greenhouse, Lever and SmartRecruiters form adapters, with HTML fixture tests.
- Deterministic field rules, answer caching and optional LLM fallback.
- Job discovery, matching, resume tailoring and cover-letter preparation.
- Local SQLite records and screenshots for reviewing application drafts.
- Profile setup, hardware/model recommendation and installation diagnostics.
- Explicit review decisions and an approved-submission path.

Default application preparation requests human review. After inspecting the draft
and screenshot, a user can explicitly approve a review request and invoke a command
that submits it. This means approved submission can be automated; it is inaccurate
to promise that every path always requires a manual final button click. CAPTCHAs
and unresolved fields may still need manual intervention. Check the destination,
resume and answers before approving, and respect the job site's rules.

## Privacy and deployment modes

The local agent defaults to Ollama and `agent/data/jobs.db`. Generated profiles,
resumes, screenshots, browser sessions and credentials can contain sensitive data.
They are excluded from Git, but are not automatically encrypted on disk.

Local-first does not mean offline: discovery contacts job boards, browser autofill
sends fields to the employer's site, and installation downloads packages and models.
Remote model configuration sends prompt data to that provider. Optional mail
integrations contact the configured mail service. The separate hosted components
use services such as Supabase and payment providers when configured. Review those
components separately before deployment; local-mode privacy claims do not describe
hosted deployments. See [SECURITY.md](SECURITY.md).

## Repository map

| Path | Purpose |
| --- | --- |
| `instaply/` | Core adapters, rules and browser actions |
| `agent/` | Source-run local discovery, document and review workflow |
| `tests/` | Core and agent regression tests |
| `worker/` | Worker integration and compatibility imports |
| `api/`, `apps/web/`, `web/`, `supabase/` | Optional hosted components |
| `apps/mcp/` | MCP integration |
| `docs/` | Design and operations notes; some describe earlier hosted work |

## Contribute

Start with [CONTRIBUTING.md](CONTRIBUTING.md). Useful work includes reproducible
setup fixes, anonymized adapter fixtures, clearer error messages and approval-gate
regressions. Report actual experience, including failures, through
[GitHub issues](https://github.com/JPNjiru-dev/Instaply/issues).
Never attach a real resume, credentials or unredacted application screenshot.

## License

[MIT](LICENSE). Preserve existing copyright and license notices when redistributing.
