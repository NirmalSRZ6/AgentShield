# Security policy

## Scope and reporting

AgentShield is an educational lab for one operator on a trusted workstation. Review the [threat model](docs/threat-model.md) before use. The current source tree and its separate static simulator are in scope. No hosted service, support window or bug bounty is offered.

Use **Security → Report a vulnerability** on the GitHub repository if private reporting is enabled. If unavailable, request a private contact channel from the maintainer without disclosing the issue publicly. Include the affected revision, operating system, component, expected behavior, actual behavior and a minimal reproduction using synthetic fixtures. Remove codes, personal information, machine paths, databases and unredacted logs. Test only copies you control.

If an operator code is exposed, stop the server immediately. Restarting generates a new code. Locking a tab alone cannot revoke a copied bearer credential. Preserve suspected database tampering for offline review and compare against a trusted copy of the previous audit head. Do not repair the evidence in place.

## Safe operation

- Keep the console on loopback. Run it interactively, with one process. Neither the launcher nor the Dockerfile is a public application server. Do not add tunnels, wildcard CORS, host mounts or a proxy to the operator API.
- Anyone with the operator code has full administrative access to both workspaces. The eight-hour expiry is enforced by FastAPI. The 15-minute idle lock is a browser safeguard. Simulated agent roles provide no separation between people.
- Use the supplied training scenarios and synthetic MCP JSON. Never enter real secrets, production configurations, private files or customer data. SQLite and downloaded reports are unencrypted. The app does not protect against a compromised host, browser or model service.
- Keep model use optional. The adapter accepts supported local tags and calls a fixed loopback endpoint. Verify the local installation independently before enabling inference.
- The hosted demo must run only from `Dockerfile.demo`. Use one worker with `AGENTSHIELD_PUBLIC=1` and the assigned Render hostname. Its separate API allows only exercise-specific operations. It has no local workspace, model routes, arbitrary MCP input, operator login or filesystem database. Each browser tab holds a temporary bearer credential in memory. Anyone with a copy could access that exercise until expiry. Never authorize real operations based on its output.

## Open dependency advisory · 26 December 2026

| Item | Finding |
| --- | --- |
| Package | Pillow 13.0.0, required by [ReportLab 5.2.0](https://pypi.org/pypi/reportlab/5.2.0/json) for the local Python environment |
| Advisory | [GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) |
| Severity and scope | Moderate denial of service in ImageMath integer division or modulo. Affected versions through 13.0.0 inclusive. |
| Remediation | No patched release listed at review. [PyPI](https://pypi.org/project/pillow/) reported 13.0.0 as current. A downgrade stays within the affected range and violates ReportLab's minimum. |
| Exposure | Both services generate text and table reports from controlled fields. No image upload or ImageMath calculation was identified. A [regression test](backend/tests/test_report_boundary.py) rejects image fields and checks that PDF generation avoids image decoding and ImageMath evaluation. Both Docker images still include Pillow. The offline static demo does not. |

Keep this finding open. When a compatible fix ships, update the exact pin in `backend/requirements.txt`, install in a clean virtual environment, run the [verification commands](README.md#verify), rebuild the container with fresh base images and scan it. Compare PDF, CSV and JSON against the same exercise before closing the finding.

## Release controls

The [CI workflow](.github/workflows/ci.yml) has read-only repository access. It checks application behavior, builds both clients, verifies the generated catalog, scans Git history, checks npm and Python package metadata and scans the runtime image. The Python checker reads exact version records from PyPI, including developer and Windows pins. It does not audit the host's global packages or replace review of transitive dependencies and build tools.

Any active finding in the pin or image checks fails its job, including advisories without a fix. There are no advisory exceptions. A successful build alone does not establish security. See the [acceptance report](docs/phase8a.md) for remaining checks and scanner limitations.
