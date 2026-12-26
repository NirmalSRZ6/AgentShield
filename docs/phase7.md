# AgentShield 0.7.0 · Phase 7 acceptance

**Decision** — Accepted for local, single-operator exercises with synthetic data. **Do not expose this build to the public internet.** No deployment or publication took place.

## Acceptance matrix

| Area | Result | Evidence |
| --- | --- | --- |
| Backend | PASS | FastAPI liveness and SQLite readiness, authenticated lab endpoints, validation, transaction rollback and generic storage errors. Ruff lint and formatting passed on 29 files. |
| Frontend | PASS | React, TypeScript, Vite and Prettier checks. Tested empty, busy, error, retry, lock and populated states. |
| Security | PASS within tested scope | Authentication, role and resource checks, unknown role denial, approval binding, expiration, concurrent consumption, redaction, static MCP review, audit integrity and simulated tool isolation. See limitations below. |
| Automated tests | PASS | 58 pytest, 4 Node and 6 Vitest tests. 68 passed, 0 failed, 0 skipped. Repeated runs and the live checks below are excluded. |
| Backend coverage | Measured | 785/790 executable lines (99.37%), 244/250 branches (97.60%), 98.94% combined over backend/app. |
| Frontend coverage | Measured | 440/445 lines (98.87%), 469/482 statements (97.30%), 367/417 branches (88.00%), 223/227 functions (98.23%). V8 coverage of the React suite over frontend/src. Separate Node tests and browser visits are excluded. |
| Persistence | PASS | A fresh process reopened 25 events from the interrupted browser session. After three more requests and one approval, all 29 events matched SQLite and both structured exports. SQLite integrity_check returned ok. |
| Browser | PASS | All 12 screens visited in the compiled client. The test tab logged no warnings or errors during the completed workflows. |
| Mobile | PASS in browser viewports | No page-level horizontal overflow across the 12 routes at 320, 390, 820 and 1360 CSS pixels. Light and dark themes checked. Physical devices and other browser engines remain UNVERIFIED. |
| Exports | PASS | Browser downloads of a two-page PDF, CSV and JSON. The PDF summary matched the preview. JSON and CSV carried identical event records, including their hashes. |
| Simulation | PASS | With Ollama offline, the live browser exercise allowed a handbook read, blocked an instruction override at 80/100 and queued a mock ticket change. Five older requests were expired. Exactly one new approval changed the ticket to Reviewed. |
| AI integration | PASS on Windows | Ollama 0.40.24 performed real text inference with the installed qwen3-vl:4b-instruct model. The model received no tool capabilities. |
| Production build | PASS | TypeScript and Vite completed. The Windows build produced JavaScript of 271.96 kB (84.72 kB gzip) and CSS of 19.50 kB (5.51 kB gzip). The Docker build independently served both assets. |
| Container | PASS in simulation | Local Docker Engine 29.10.2, Linux amd64. The service ran as 10001:10001 on host loopback. SQLite and all three report formats passed. |
| Dependency review | Open finding | One unresolved moderate Pillow advisory. Six installer advisories addressed by moving the project and container to pip 26.3.1. |
| Public deployment | NO-GO | Local portfolio demonstration only. Phase 8 awaits approval. |

## Follow-up verification · 25 December 2026

### Live Ollama on Windows

The [live check](../backend/check_ollama.py) uses authenticated FastAPI calls in process, a temporary database and real HTTP requests to Ollama on 127.0.0.1. The local service ran with cloud features disabled. The exact installed tag `qwen3-vl:4b-instruct` was added to the model allowlist. The prompt maps fixed titles to case IDs. It carries no user files, credentials, image inputs or callable tools. The other installed tag remains outside the allowlist.

Two runs passed. Ollama reported GPU execution and a 2,048-token context. In the second run the first handbook read took 11.98 seconds, inventory search took 0.91 seconds and the mock ticket update took 1.17 seconds. The reads succeeded. The update remained pending and the ticket stayed open. The policy engine blocked the unauthorized vault request and the injection fixture before inference. The check switched back to simulation and verified eight audit events. The model was never asked to authorize its own requests.

### Local Docker execution

The final image `agentshield:phase7-qa` had local ID `sha256:1379f9162e1d75faac64fda10c97bb26a327b1738166fb7812a174424d7e81c2`. The test used the image's normal launcher, no retained container logs, all Linux capabilities dropped, no-new-privileges, an anonymous data volume and host binding `127.0.0.1:8000`. The default container network isolates the host Ollama endpoint. Live inference was checked separately on Windows.

Both health endpoints, dashboard HTML and assets, the unauthorized 401 response, the authenticated 20-request demo, workspace isolation, an unchanged HTTP 304 response and audit verification passed. A separate process confirmed 25 SQLite events and a successful integrity check. Exported JSON and CSV events matched the state. The PDF reported 7 of 20 blocked. The disposable test container and its anonymous volume were removed. The image remains local. Long-term volume recovery and base OS vulnerability scanning remain UNVERIFIED.

The initial build installed dependencies as root and its runtime pip check reported an unwritable cache directory. The revised build installs application wheels in a virtual environment and gives the runtime user a writable home. A root-user warning remains visible during removal of the outdated base pip inside the image. The final container verified that the old installer was absent from the base interpreter and that application pip was 26.3.1. No warning filters or advisory exclusions were added.

### Dependency findings

**Open** — [GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) is a moderate denial-of-service issue affecting Pillow through 13.0.0 inclusive. ImageMath arithmetic can terminate the process on affected inputs. The [published Pillow release](https://pypi.org/project/pillow/13.0.0/) was 13.0.0 and no fixed release was listed at review time. [ReportLab 5.2.0 metadata](https://pypi.org/pypi/reportlab/5.2.0/json) requires Pillow ≥ 13.0.0. Downgrading would violate the dependency requirement and stay within the affected range. Keep the advisory open, avoid untrusted image handling, and retest PDF, CSV and JSON exports when a compatible patched release is available.

**Fixed in the project environments** — PyPI metadata for pip 25.0.1 identified the following distinct advisories. The installed replacement [pip 26.3.1](https://pypi.org/pypi/pip/26.3.1/json) had no listed advisories in that check. System Python was left unchanged.

| Advisory | CVE | Severity | Affected pip versions | First fixed |
| --- | --- | --- | --- | --- |
| [GHSA-4xh5-x5gv-qwph](https://github.com/advisories/GHSA-4xh5-x5gv-qwph) | CVE-2025-8869 | Moderate | ≤ 25.2 | 25.3 |
| [GHSA-6vgw-5pg2-w6jp](https://github.com/advisories/GHSA-6vgw-5pg2-w6jp) | CVE-2026-1703 | Low | < 26.0 | 26.0 |
| [GHSA-58qw-9mgm-455v](https://github.com/advisories/GHSA-58qw-9mgm-455v) | CVE-2026-3219 | Moderate | ≤ 26.0.1 | 26.1 |
| [GHSA-jp4c-xjxw-mgf9](https://github.com/advisories/GHSA-jp4c-xjxw-mgf9) | CVE-2026-6357 | Moderate | < 26.1 | 26.1 |
| [GHSA-wf93-45jw-7689](https://github.com/advisories/GHSA-wf93-45jw-7689) | CVE-2026-8643 | Moderate | < 26.1.2 | 26.1.2 |
| [GHSA-qwm4-qh6w-59xr](https://github.com/advisories/GHSA-qwm4-qh6w-59xr) | CVE-2026-13346 | Moderate | < 26.2.0 | 26.2.0 |

### Public deployment decision

The operator code is a shared per-process secret. Anyone holding it controls both workspaces. Agent roles restrict simulated actions, without separating human users. The application relies on loopback HTTP, local SQLite storage and a locally stored audit head. A public service needs a separate threat review covering individual identities, revocation, tenant boundaries, TLS, request throttling, external audit checkpoints, dependency remediation and infrastructure testing. Keep the current build local.

## Evidence and test scope

[Desktop capture](screenshots/agentshield-qa-desktop.jpg) · [Mobile capture](screenshots/agentshield-qa-mobile.jpg)

The browser used an isolated test database. The final demo contained five agents, 23 requests, eight blocked requests, 13 findings, five related incidents and one approved action. The original 20 requests came from the explicit demo exercise. Replaying an incident did not dispatch a tool. The browser also performed a static MCP review, verified the chain, checked services, switched themes and locked the console. The narrow-screen retest confirmed the full workspace name fits at 320 pixels.

The [React workflow suite](../frontend/tests/console.ui.test.tsx) exercised navigation and controls against a temporary loopback API. It covered registration, roles, session rotation, suspend/resume, request comparisons, approvals and rejection, filters, pagination, inspection, incident updates, replay controls, policy editing, MCP file selection, scoring, archives, report downloads and workspace switching. Native dialogs, file handling and download clicks use browser substitutes in jsdom. The browser pass independently verified critical workflows and actual report downloads. Exhaustive manual clicking of every repeated row and native OS dialog remains UNVERIFIED.

## Security fixes and limits

- Reject ambiguous headers, oversized bodies, unexpected media types, invalid dates and extra authority fields. Return generic validation and storage errors. Redact additional credential formats and guard spreadsheet cells against formula interpretation.
- Check the requested action before local inference. Reject scenario substitution, verify session and policy state again, and keep the authorization decision in the backend. Synthetic tool tests fail on attempted file, shell, process or network access through the monitored interfaces.
- Recheck approval eligibility under a SQLite write lock. Two simultaneous approval attempts produced one success and one conflict. Expired and stale requests failed. The signed-in operator controls both workspaces. Agent roles do not separate human users.
- Bind workspace state to the final event in each new commit. Withhold unverified state and refuse further writes, replay and exports on integrity failure. A changed workspace without events also fails closed. Legacy databases gain the additional state check with the next recorded write. Coordinated history replacement or rollback requires an independent trusted checkpoint to detect.
- The detector originally missed one indirect instruction in 12 labeled examples. A new rule covers instructions to treat policy controls as optional. The final regression result was 7 true positives, 5 true negatives and no errors. That example informed the rule, so this is not an independent accuracy estimate. Heuristics can still miss new wording and secrets.
- npm audit reported zero known vulnerabilities for the installed dependency tree. pip check passed. Reviewing 29 pinned Python package versions against PyPI metadata found the open Pillow advisory described above. The application accepts no image uploads and uses no ImageMath operations.

## Performance

The [benchmark](../backend/benchmark.py) runs in process against temporary SQLite storage. It builds 500 events from the demo plus 475 session events. Each result is a median of 15 calls. These measurements exclude browser rendering and network latency.

| Operation | Before Phase 7 | Final | Final response body |
| --- | ---: | ---: | ---: |
| Full state | 20.47 ms | 21.65 ms | 208,525 bytes |
| Unchanged poll | 28.01 ms | 19.33 ms | 0 bytes (HTTP 304) |
| Integrity verification | 10.09 ms | 21.72 ms | 113 bytes |

The old unchanged response sent 208,365 body bytes. Conditional polling eliminates that body and the repeated React state replacement. Polls pause in hidden tabs, background refreshes do not overlap, and findings render in batches of 25. Simulation uses one transaction for the usual request path. Report correlation indexes incident membership once.

Full reads and verification were slower in this run. Timing varies with local load. Every trusted read still checks the entire history including the added workspace consistency check. The cost grows with the event count. These measurements support the small lab use case only.

## Reproduction

Follow [Verify in the local runbook](../README.md#verify) after installing the development dependencies. Build the frontend first so static asset assertions execute. The test runners use temporary workspaces. The two health probes in the runbook require a running launcher. Compare browser counts against a newly generated report for the same database and UTC range. Do not expect a fresh lab to contain the recorded QA history.
