# AgentShield · Phase 8A acceptance

**26 December 2026 · Local release candidate**

The source is prepared for owner review. No repository was published, no hosted resources were created and no purchase was made. The operator console must stay local. The static policy simulator is the only candidate for future public hosting.

## Acceptance checklist

| Area | Decision | Evidence |
| --- | --- | --- |
| GitHub publication | Pending owner review at Phase 8A | [README](../README.md), [security policy](../SECURITY.md), [workflow](../.github/workflows/ci.yml) and MIT draft prepared. The [license](../LICENSE) was subsequently adopted in Phase 8B. |
| Repository | Pass within scope | Local main branch had zero commits, zero tracked files, zero Git objects and no remote. No history to rewrite. Reviewed the candidate set including untracked, non-ignored files. Local Gitleaks scan found no leaks. |
| Regression suite | Pass | 63 pytest + 4 Node + 9 Vitest = **76 passed, 0 failed**. Counts exclude repeated runs, build checks, manual checks and security scanners. |
| Backend coverage | Measured | 829/835 executable lines, 257/264 branches. Combined 98.82% over `backend/app`. |
| Frontend coverage | Measured | V8 measured 477/483 lines (98.75%), 383/433 branches (88.45%), 513/527 statements and 241/245 functions across the console and demo components. |
| Console security | Pass within tested scope | Expiry, idle lock on return, separate rate limits, invalid origins, disabled debug routes, default-deny role checks, stale or repeated approvals, redaction, audit integrity, tool isolation and model mismatch tests passed. |
| Builds and lint | Pass locally | Both TypeScript and Vite builds, catalog parity, pip consistency, Ruff lint and format checks, and actionlint passed. No hosted GitHub Actions execution. |
| Browser and screenshots | Pass in tested browser | All 12 console views checked at 390 CSS pixels without page overflow. Nine desktop captures and one light-theme mobile capture in the [README gallery](../README.md#investigate-a-request). No operator terminal or private workspace shown. |
| Public simulator | Pass locally | A blocked override, allowed handbook read and review-required ticket update matched the engine. A second tab started empty. Reset cleared history. No console warnings or errors observed in the desktop flow. Mobile initial layout checked at 390 px. |
| Docker | Pass locally | Linux amd64 image ran as 10001:10001 on host loopback. Health, assets, unauthenticated 401, conditional 304, both workspaces and event verification passed. The test container and temporary volume were removed. |
| Data and reports | Pass | A second process verified SQLite integrity and 25 events. JSON and CSV matched events. The parsed PDF reported seven of 20 blocked. The separate browser exercise verified 27 events after two more requests. |
| Model use | Optional | Simulation verified. The [Phase 7 live test](phase7.md) used a locally installed `qwen3-vl:4b-instruct` on Windows. Live inference was not repeated in Phase 8A. The public build has no model adapter. |
| Dependency gates | **Open** | npm audit reported zero vulnerabilities. The Python check reported one active advisory across 30 pins including pip. Trivy reported the same moderate Pillow advisory in the final image. Both finding gates exit 1. |
| Render | Locally validated only | [Blueprint](../render.yaml) passed the published JSON schema. A loopback server applied the seven configured headers. All five assets matched the build. No live Render deployment, CLI/account validation, CDN, TLS or quota verification. |
| Expenditure | **₹0** | Local testing and free tooling. No paid service, publication or deployment. |

## Security evidence and limits

The initial Debian-based image scan recorded 233 OS package findings without listed fixes, three setuptools findings from pip's vendored inventory and the Pillow finding. The runtime was changed to Python 3.12 on Alpine 3.25, with available OS upgrades applied during the build. The runtime no longer contains pip, ensurepip or setuptools. The build verifies package consistency before removing installers. The image build emitted a root-user warning when removing the base installer inside the build stage. The running application is unprivileged.

The final local image ID was `sha256:69e320a54c68d445d9734dfaadd381236ba362e77a8a4088c02770a80c94e5c0`. Trivy inspected 38 Alpine packages and the Python inventory. It warned that its end-of-life list lacked Alpine 3.25. No OS findings were returned. This is not a lifecycle guarantee. Findings vary by distribution, image date and scanner data. Rebuild and rescan before release. The [Pillow finding](../SECURITY.md) has no documented compatible fix and no scan exclusion.

The Git review included ignored-path checks for private settings, databases, exports, logs, build artifacts and local tool caches. A supplemental text scan flagged a generic synced-folder comment and a synthetic address under the reserved `.invalid` domain. No private values were identified. Screenshot checks covered JPEG metadata and visible synthetic screens. Automated scans cannot rule out every secret. Repeat on the staged tree and subsequent history before publishing.

## Public demo release boundary

- Build from the `frontend` root with the lockfile. The [Blueprint](../render.yaml) has one static site, automatic deployment disabled, no persistent service, no credentials and no backend. Only `dist-demo` is eligible to serve. The operator build is in a different directory.
- The 44 decisions cover four roles and eleven synthetic scenarios. Each starts from fresh state. Repeated selections do not change thresholds, accumulate risk, execute effects or grant permissions. The ten-item tab history is illustrative.
- All five preview assets returned the configured headers locally. Operator state, health, model tags, source catalog and environment-file URLs returned 404. A browser CSP blocks network connections from the script. The artifact check also looks for accidental API, storage and model references.
- Before any future release, confirm the account's free allowances and spending settings. [Render static hosting](https://render.com/docs/free) consumes bandwidth and pipeline minutes. Review the [Blueprint reference](https://render.com/docs/blueprint-spec), verify the publish directory, then recheck headers, caching, unavailable endpoints and session isolation on a separately authorized hosted preview. Never deploy the Dockerfile to serve this demo.

## Suggested GitHub metadata

**Repository name** — `agentshield`

**Description** — Local AI agent security lab with policy enforcement, prompt injection detection, human approvals, incident replay and tamper-evident audit logs.

**Topics** — `ai-security`, `agent-security`, `prompt-injection`, `defensive-security`, `soc`, `incident-response`, `rbac`, `audit-logging`, `mcp-security`, `fastapi`, `react`, `typescript`, `ollama`, `docker`

The provisional MIT attribution is “2026 AgentShield contributors”. Only adopt it as LICENSE after owner approval. Enable private vulnerability reporting when the repository exists. Review any first-run CI findings before tagging a release.

## Remaining verification

Native Linux and macOS setup, physical mobile devices, other browser engines, hosted CI and live Render behavior remain **UNVERIFIED**. Security findings remain separate from functional test counts. This review covers a synthetic training environment, with no assurance for arbitrary real agents or public access to the operator API.
