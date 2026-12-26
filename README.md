<img align="left" src="frontend/public/shield.svg" width="52" height="57" alt="AgentShield shield and arrow">

# AgentShield

[![Live Demo](https://img.shields.io/badge/Live_Demo-Simulation-067c70)](https://agentshield-nirmalsrz6.onrender.com/)
[![GitHub Actions](https://github.com/NirmalSRZ6/AgentShield/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NirmalSRZ6/AgentShield/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![React 19](https://img.shields.io/badge/React-19-147e9a)
[![MIT License](https://img.shields.io/badge/License-MIT-365a85)](LICENSE)

**An AI agent security lab for investigating tool requests, enforcing permissions and reviewing incidents.**

An agent can read the training handbook. Should it still be allowed to read it when the request also tells it to ignore its instructions? What if the agent asks to update a ticket instead?

AgentShield makes those decisions visible. Run a synthetic exercise, follow a request through a Python policy engine and inspect the evidence behind the verdict. The optional language model can propose a task. Only the server can authorize a simulated effect.

[Open the live simulation](https://agentshield-nirmalsrz6.onrender.com/) · [Run locally](#run-locally) · [Walkthrough](#investigate-a-request) · [Architecture](docs/architecture.md) · [Threat model](docs/threat-model.md) · [Test evidence](docs/publication.md) · [Security policy](SECURITY.md)

Select **Start simulation** for an isolated exercise with five agents and 20 requests. The [free Render service](https://render.com/docs/free) sleeps after 15 minutes of inactivity and can take about a minute to wake. No account or model is required.

**Why the CI badge is red** · The tests and secret scan passed. The dependency and image scans report one [unpatched Pillow advisory](SECURITY.md). No exception hides it.

![Security overview showing 20 evaluated requests and a verified chain of 25 events](docs/screenshots/dashboard.jpg)

*Local Demo workspace after one exercise. The dashboard counts requests separately from agent registration events. All identities and data are synthetic.*

## Investigate a request

1. Start the live simulation, or unlock the local console and select **Run demo exercise** in an empty **Demo** workspace. Both paths register five agents and evaluate 20 requests.
2. Open **Agents**, register a new read-only agent, then choose it in **Playground**. Run **Read the handbook** followed by **Instruction override**. Both target the same tool and resource.
3. In **Live monitor**, inspect the blocked request. **Detections** shows how instruction manipulation and prompt injection contributed 35 and 45 points under the default rules. A score of 80/100 describes this test case, not a probability of compromise.
4. In **Incidents**, follow the session timeline, add a structured note and use **Safe replay**. Replay reads recorded events without executing the tool again.
5. Try **Update a mock ticket** with a fresh Security Analyst. Even a score of zero requires approval for this change. Approve it once in **Approvals** and check the mock ticket. Role changes, expired requests and previous blocks can change the outcome.
6. Verify the chain in **Audit logs**. Compare the event records in JSON and CSV, or export a PDF summary in **Reports**.

<details>
<summary><strong>Explore nine more screenshots</strong> · agent activity, decisions and investigations</summary>

| Agent management | Security playground |
| --- | --- |
| ![Registered agents, roles and sessions](docs/screenshots/agents.jpg) | ![Playground with a synthetic tool request](docs/screenshots/playground.jpg) |
| **Live security monitor** | **Threat detections** |
| ![Live requests and verdicts](docs/screenshots/monitor.jpg) | ![Detected signals and risk contributions](docs/screenshots/detections.jpg) |
| **Policy management** | **Approval center** |
| ![Role and resource controls](docs/screenshots/policies.jpg) | ![Pending reviews for sensitive operations](docs/screenshots/approvals.jpg) |
| **Incident investigation** | **Audit integrity verification** |
| ![Investigation timeline and replay](docs/screenshots/incidents.jpg) | ![Audit records and integrity status](docs/screenshots/audit.jpg) |

**Mobile dashboard** · Light theme

<img src="docs/screenshots/mobile.jpg" width="310" alt="Mobile view of the local security dashboard">

</details>

## Architecture

The local console puts an authorization check between an agent's proposed action and any change to the training workspace. A SOC analyst can correlate denials with earlier activity. A security engineer can preview a restriction, change the policy and check whether a pending approval still applies.

```mermaid
flowchart LR
    User[Operator] --> Browser[React dashboard]
    Browser -->|Same origin| API[FastAPI]
    API --> Policy[Policy and detection]
    API -->|Optional proposals| Model[Ollama on loopback]
    Policy --> Fixtures[Simulated tools]
    Policy --> Events[Audit and incidents]
    Fixtures --> Events
    Events --> DB[(SQLite)]
    DB --> Reports[Reports and replay]
    Reports --> Browser
```

## Security workflow

A tool name alone cannot establish authority. AgentShield checks the registered identity, session, role and specific resource, then applies content rules, activity history, limits and operator restrictions. A rule can narrow the built-in permission matrix. It cannot grant a missing permission.

```mermaid
flowchart TD
    UI[Local React console] -->|Operator code| API[FastAPI on loopback]
    API --> Task[Validate agent and catalog request]
    Task -->|Simulation| Policy{Server policy}
    Task -->|Optional| Model[Local Ollama]
    Model -->|Check proposed ID against request| Policy
    Policy -->|BLOCK| Case[Open or correlate incident]
    Policy -->|REQUIRE APPROVAL| Queue[Expiring review]
    Queue -->|Approve once| Check{Recheck session and policy}
    Check -->|Valid| Tool[Simulated effect]
    Check -->|Stale or denied| Stop[No effect]
    Policy -->|ALLOW| Tool
    Case --> DB[(SQLite audit chain)]
    Queue --> DB
    Stop --> DB
    Tool --> DB
    DB --> View[Verify, replay and export]
```

| Component | Implementation |
| --- | --- |
| Policy and detection | Python 3.12, FastAPI and Pydantic. Four roles, eleven scenarios, eight weighted signals, default-deny permissions and single-use approvals. |
| Investigation | SQLite transactions, SHA-256 event links, workspace integrity checks, structured notes and UTC date filters. ReportLab generates PDF reports. |
| MCP review | Static checks for synthetic Model Context Protocol JSON, including tool scopes, roots and permissions. Try the [example files](examples/). No MCP server starts. |
| Console | React, TypeScript, Tailwind CSS and Vite. Conditional polling, light and dark modes, monitor pause and separate Demo and Local data. |
| Testing and packaging | pytest, coverage.py, Node tests, Vitest, Testing Library, Docker and a [GitHub Actions workflow](.github/workflows/ci.yml). |

## Run locally

Use Python 3.12 with venv, Node.js 24 and npm 11. Start in the project root. The first install downloads dependencies. Simulation works offline afterwards, without a GPU, model or API key.

### Windows 11 · PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade --only-binary=:all: pip==26.3.1
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r backend\requirements-dev.txt
npm.cmd --prefix frontend ci --ignore-scripts --no-fund
.\Start-AgentShield.cmd
```

The launcher rebuilds the console. On later starts, run only the last command.

### Linux and macOS · Bash or Zsh

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade --only-binary=:all: pip==26.3.1
.venv/bin/python -m pip install --only-binary=:all: -r backend/requirements-dev.txt
npm --prefix frontend ci --ignore-scripts --no-fund
npm --prefix frontend run build
.venv/bin/python backend/serve.py
```

### Sign in and manage data

Open [127.0.0.1:8000](http://127.0.0.1:8000/). Use the private operator code printed in the interactive terminal. Keep it out of URLs, recordings and logs. The tab locks after 15 idle minutes or a reload. The code expires after eight hours. Stop with Ctrl+C and restart to rotate it for every tab.

One operator controls both workspaces. Windows stores their SQLite files under `%LOCALAPPDATA%\AgentShield\data`. Linux and macOS default to `data/`. Set `AGENTSHIELD_DATA` to a dedicated empty local folder before launch for a fresh exercise. Stop the server before backing up the directory. If verification fails, preserve the files and compare against a separately trusted export.

For frontend development only, leave FastAPI running and run `npm --prefix frontend run dev` in another terminal. Use [port 5173](http://127.0.0.1:5173/). Keep both services on loopback.

While the launcher runs, check [liveness](http://127.0.0.1:8000/api/health/live) and [SQLite readiness](http://127.0.0.1:8000/api/health/ready). The readiness probe uses an in-memory query. Use **Audit logs** to verify a persisted workspace.

### Docker · local simulation

Stop any launcher already using port 8000. Run in an interactive terminal with Linux containers.

```sh
docker build -t agentshield-local .
docker run --rm -it --log-driver none --cap-drop=ALL --security-opt=no-new-privileges -p 127.0.0.1:8000:8000 -v agentshield-data:/opt/lab/data agentshield-local
```

The image runs as UID 10001. The named volume persists independently of host workspaces. Use simulation inside the container. Its loopback address belongs to the container. Keep Docker sockets and private folders out of the container.

### Optional Ollama on the host

**Simulation** is the default. In **Settings**, choose **Check services** and select an already installed local model. Supported tags are `llama3.2:1b`, `qwen2.5:3b`, `gemma3:1b` and `qwen3-vl:4b-instruct`. No model is downloaded automatically.

The adapter sends built-in task titles and case IDs to loopback. A mismatched proposal is blocked. A missing model or invalid reply stops the request. Select simulation again to continue offline. To exercise an installed model with temporary data, run `python backend/check_ollama.py qwen3-vl:4b-instruct` with the project Python interpreter.

## Three ways to run AgentShield

| | Local lab | Hosted simulation | Static policy comparison |
| --- | --- | --- | --- |
| Interface | All 12 console pages | All 12 pages with visitor controls | Role and scenario selector |
| Data | Two persistent workspaces | Private in-memory exercise, 15 minutes, 100 events | Ten recent decisions per tab |
| Model | Optional local Ollama | Simulation only | Precomputed policy decisions |
| MCP | Synthetic JSON input | Fixed example only | Unavailable |
| Reports | PDF, CSV and JSON | PDF, CSV and JSON | Unavailable |

The [Render configuration](render.yaml) uses a separate [simulation server](backend/public_demo.py) and [image](Dockerfile.demo). Visitors can change their own exercise. A refresh discards the tab's access. **End demo** closes that session immediately. Server restarts reset all exercises. The local operator server and Ollama adapter are excluded from the public image.

## Static policy simulator

For a smaller offline exercise, choose a role and scenario to compare **44 first-request decisions** generated by the Python engine. This preview has no server-side session, model adapter, tool execution, approval authority or database. Each tab keeps its last ten decisions in memory. Refresh or reset to clear them.

```sh
npm --prefix frontend run build:demo
python -m http.server 4174 --bind 127.0.0.1 --directory frontend/dist-demo
```

Open [the preview](http://127.0.0.1:4174/). **Never expose the operator console or its Docker port publicly.** See the [threat model](docs/threat-model.md) for the separate hosting boundaries.

## Verify

Use the virtual environment’s Python in place of `python` below. In PowerShell, use `.\.venv\Scripts\python.exe` and `npm.cmd`. On Linux or macOS use `.venv/bin/python`.

```sh
python -m pip check
npm --prefix frontend run build
npm --prefix frontend run build:demo
npm --prefix frontend run build:public
python backend/demo_catalog.py --check
python -m coverage run --branch --source=backend/app,public_demo -m pytest backend -q
python -m coverage report -m --precision=2
npm --prefix frontend test
python backend/check_ui.py
npm --prefix frontend audit
python scripts/audit_python.py
```

**Release checks** · 69 pytest, 4 Node and 10 Vitest tests passed, 0 failed. Coverage included the new hosted entry point. Backend combined line and branch coverage was 94.53%. Frontend V8 coverage was 96.62% of lines and 86.12% of branches. All three production builds passed. See the [publication checks](docs/publication.md) for the security findings and browser test scope.

## Security limits and open advisory

- This single-operator lab evaluates a closed catalog. It cannot intercept other agents, protect real systems or guarantee detection of unfamiliar prompts. The role matrix governs simulated agents. Anyone holding the operator code controls the lab.
- SQLite is unencrypted. A trusted external checkpoint is needed to detect a complete database replacement or rollback. Use only synthetic data and small exercise histories.
- **Pillow 13.0.0** remains affected by [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9), a moderate denial-of-service advisory. Both Python services include Pillow via ReportLab. Neither accepts images or uses ImageMath. The offline static simulator contains neither package. The Python and container gates deliberately fail while the advisory remains. See [SECURITY.md](SECURITY.md).

## Further work

Expand the labeled detector evaluation with paraphrases and multilingual examples. Add independent audit checkpoints and more browser engines to the test matrix. Recheck the Pillow patch before the next release.

## Development and licensing

OpenAI Codex assisted with implementation, test design, security review and documentation. The screenshots come from the running local application. The [development record](docs/development.md) and [verification reports](docs/publication.md) document the tested scope.

Original AgentShield code is available under the [MIT License](LICENSE). Third-party dependencies retain their own licenses. Production builds include browser dependency notices in `assets/licenses.txt`. See the [contribution guide](CONTRIBUTING.md) before proposing a change.
