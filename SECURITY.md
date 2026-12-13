# Security policy

## Report a vulnerability privately

Email **hello@asion.ai** with a description, affected commit, reproduction steps
and likely impact. Do not open a public issue containing secrets or exploit details.
Do not send live credentials or other people's personal data. Response time depends
on maintainer availability; no guaranteed response or remediation SLA is offered.

## Deployment boundaries

The local agent runs from `agent/` and defaults to a local Ollama endpoint. Its
default database is `agent/data/jobs.db`, with profile and resume JSON in
`agent/data/`. Configuration can change the database and provider endpoints.
Screenshots, application documents, cookies and mail tokens also need protection.
Local storage is not automatically encrypted; use OS account controls and disk
encryption where appropriate.

Local mode still makes network requests to job sources and application websites.
Remote model providers receive relevant prompt data when selected. Optional mail
features contact their configured mail providers. Installation and updates contact
package registries, browser distributors and model services. Inspect configuration
and code before supplying credentials; there is no universal three-endpoint limit.

The optional `api/`, web apps, MCP and worker integrations have separate service
and credential requirements. Hosted deployments can use Supabase, external model
providers, auth and payment services. Local-mode assurances do not cover those
components. Review [docs/SECURITY.md](docs/SECURITY.md), environment examples and
access policies before deploying them.

## Application approval

Review preparation and submission are distinct operations. The agent records
review requests, and the approved-submission command can click submit after an
explicit approval. Inspect destination, attachments and answers before approval.
Report approval bypasses, duplicate submission bugs and cross-user data exposure.
Do not use real employer submissions to test a suspected vulnerability.

## Safe development

- Install from the intended GitHub source checkout and inspect the commit; no
  PyPI publication or release-signature verification is asserted here.
- Keep `.env` files, mail credentials, browser profiles, resumes and screenshots
  out of version control. Git ignores are a guardrail, not a secret scanner.
- Use synthetic profiles and isolated test databases. Disable dotenv loading and
  block external requests for tests. Do not use production credentials.
- If a secret was committed, removing it from the latest tree is insufficient:
  rotate it and assess history exposure before any history rewrite.
- Avoid exposing local review or model endpoints to the public internet.

## Support scope

Security work targets the default branch. No stable release or long-term support
policy is currently promised. Dependency vulnerabilities, unsafe submission paths,
credential leaks and unintended disclosure of application data are in scope.
Third-party service flaws should also be reported to that service's maintainers.
