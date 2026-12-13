# Open-source maintenance roadmap

This is a prioritized work list, not a claim that these outcomes are complete.

## Establish a reproducible local baseline

- Keep source-install instructions aligned with package dependencies and Python versions.
- Exercise core adapters and review gates in CI on supported operating systems.
- Validate a complete local workflow using a synthetic profile and an owned test form.
- Add installation and wheel-content smoke checks before the first tagged release.

## Improve contribution quality

- Expand anonymized fixtures for form variations and inaccessible fields.
- Track known limitations with reproducible examples and regression tests.
- Review open dependency PRs individually, especially major SDK upgrades.
- Reduce duplication between the local agent and optional hosted components.
- Document a verified release and upgrade process before advertising stable installs.

## Demonstrate usefulness

- Invite real users to try the documented installation and report redacted failures.
- Record actual supported workflows and operating systems from reproducible testing.
- Collect voluntary, anonymized feedback; publish usage claims only with evidence.
- Maintain issues, review contributions and publish release notes as work lands.

Repository polish cannot substitute for meaningful usage or ecosystem importance.
No stars, testimonials, download counts or application outcomes should be invented.
