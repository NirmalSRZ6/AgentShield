# AgentShield publication and deployment checks

**26 December 2026** · [Public source](https://github.com/NirmalSRZ6/AgentShield) · [Live simulation](https://agentshield-nirmalsrz6.onrender.com/) · [GitHub Actions run](https://github.com/NirmalSRZ6/AgentShield/actions/runs/51927904109)

The deployed application revision was [7d68cbb](https://github.com/NirmalSRZ6/AgentShield/commit/7d68cbbdd5a8eb2c277b7498c8883f3b4461aee6). This document records a point-in-time verification, including the open security finding. The [Phase 8A review](phase8a.md) describes the earlier static preview.

## Checks

| Area | Outcome | What was checked |
| --- | --- | --- |
| Public repository | PASS | Public main branch, source tree, 15 topics, MIT license detection, original SVG and ten real README screenshots. The files matched the repository. Private vulnerability reporting was enabled. |
| Secrets | PASS | Candidate files and history scanned with Gitleaks. Private paths and high-risk file types checked separately. Git uses a no-reply attribution. No leak identified. |
| Tests | PASS | 69 pytest, 4 Node and 10 Vitest tests. Local release runs and hosted test job passed. Repeated executions are counted once. |
| Coverage | PASS | Local coverage.py measured 94.53% combined across backend/app and public_demo. V8 measured 486/503 lines and 416/483 branches. Coverage now includes the dedicated public server and new visitor UI paths. |
| Production builds | PASS | Local console, hosted console and static comparison exercise compiled. The hosted artifact check rejects operator login, upload and model controls. |
| Docker | PASS | Non-root operator and public images exercised on Linux amd64. The visitor container honored a custom port. A restart rejected the old visitor credential. No model adapter, operator launcher or SQLite files were found in the running public container. |
| GitHub Actions | PARTIAL | Tests and Git history checks passed. Both images built. The dependency and two Trivy jobs failed on the single Pillow advisory. npm reported zero vulnerabilities. |
| Hosting | PASS | One Singapore web service on Render Free, manual deploys, no external database, persistent disk, AI key or keep-alive. HTTPS, readiness, bundled assets and API requests verified. |
| Visitor isolation | PASS | Two live sessions had different histories. Registering a new synthetic agent in one left the other unchanged. Ending a session revoked access. Requests for the local workspace, model controls and arbitrary MCP text were rejected. |
| Browser | PASS | All 12 views checked at 390, 820 and 1366 CSS pixels without page-level horizontal overflow. Both themes, visible loading state, refresh and a new session were checked. No console errors or warnings observed in the exercise. |
| Investigation | PASS | Registered a read-only agent, inspected the live monitor, ran a handbook request, previewed policy, inspected detections, approved once, replayed an incident and verified 28 audit events. The fixed MCP example returned four findings. |
| Reports | PASS | Browser download events observed for PDF, CSV and JSON. A separate hosted API exercise checked the PDF summary and compared JSON and CSV events to session state. |

## Security and availability

Only synthetic exercises are in scope. The hosted image uses the [visitor server](../backend/public_demo.py) and does not mount the operator API router. The two interfaces share selected handler functions. The service issues a random session credential kept in browser memory. Each credential is scoped to one temporary SQLite database. Never enter private information or copy visitor credentials into reports.

The session lasts up to 15 minutes and permits 100 audit events. Use **End demo** to close it earlier. Refresh loses the tab's credential. A new session starts a fresh exercise. Render may spin down the free service when idle and shared quotas can temporarily limit access. See [free service limits](https://render.com/docs/free). The [Blueprint](../render.yaml) records the intended configuration for the existing manually managed service. Avoid provisioning a duplicate.

[GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) affects Pillow 13.0.0. No patched version was listed during review. Each Python image scan reported one medium finding. The scanner also warned that Alpine 3.25 was absent from its end-of-life list. See [SECURITY.md](../SECURITY.md) for the exposure assessment and retest plan.

## Limits of the review

These exercises do not establish effectiveness against arbitrary prompts or production attackers. Browser widths were emulated in one desktop browser engine. Physical phones, additional engines, native macOS setup and sustained high traffic remain unverified. The broad error-handling cases were tested locally. Production outages were not induced for testing.
