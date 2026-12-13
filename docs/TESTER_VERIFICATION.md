# Reproducible tester verification

Use the source-install steps in QUICKSTART.md and synthetic identity details.
Never test submission on an employer's form without intending to apply.

## Maintainer checks

The dedicated `browser_tests` suite launches real Chromium and intercepts all
browser requests. An owned HTML form receives synthetic Jane Doe details; no
employer or model endpoint is contacted. Three cases verify draft-only autofill,
a review-required hold and an explicitly enabled synthetic submission with a
visible confirmation. Run:

```bash
python -m pip install -e ".[dev]"
python -m playwright install chromium
python -m pytest -q browser_tests
```

These checks complement the core SQLite approval/recovery regression tests.
They do not establish compatibility with live ATS forms or a complete real-user
installation, hosted authentication, resume upload, email or billing workflow.

## Real tester reports

Ask willing testers to follow QUICKSTART.md, record the commit and their platform,
and report the furthest step actually completed using the **Tester feedback**
issue template. Include redacted failure details. Do not publish names, resume
contents, screenshots or job outcomes without permission. Do not count automated
test runs as users, and do not infer a user total from GitHub stars or downloads.

Maintain an evidence table only when reports exist: report link, tested commit,
platform, verified step and unresolved issue. No external tester reports have
been independently verified in this work. That evidence must come from people
who actually try the project; the template is collection infrastructure.
