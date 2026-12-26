# Architecture

The local lab runs as a single FastAPI process with a same-origin React, TypeScript and Tailwind client. SQLite stores a small, single-operator lab. All scenario data and tool effects are synthetic.

## Hosted simulation boundary

The public image builds React in public-demo mode and runs only `backend/public_demo.py`. Render supplies the external hostname and port. The server binds to 0.0.0.0 on that port behind Render TLS. The readiness URL is `/api/health/ready`. The image omits the operator launcher, local ASGI app and model adapter. The local lab still uses its own Dockerfile.

1. A same-origin request to `POST /api/session` creates a fresh in-memory SQLite connection and runs the synthetic exercise. Only the response carries the new random credential. The browser retains it in React memory.
2. The single-worker server checks the host, origin, workspace, bearer credential and expiry. A request-scoped context binds the corresponding database to the shared policy and investigation handlers. An explicit list of endpoints excludes operator mode switches and file input. The public run handler calls only the simulation path.
3. Each session admits one active operation, at most 100 events and 15 minutes of use. End demo closes the connection. A cleanup task drops expired sessions. A restart invalidates every session. The client refreshes on actions and tab visibility changes without a background keep-alive.
4. Request budgets per minute cover session creation (12), API traffic (600 total and 90 per visitor) and reports (45 total and 8 per visitor). At most 32 sessions can coexist. JSON bodies are limited to 4 KiB. The public process has no persistent disk or database service.

## Offline static simulator boundary

`backend/demo_catalog.py` evaluates every scenario for each registered role using a fresh initial state and no history. It exports only public fixtures and decision evidence. Run `python backend/demo_catalog.py` after changing policy, review the JSON diff and run the catalog parity test. CI checks exact reproducibility.

`frontend/demo/` imports that snapshot into a distinct Vite entry. Its build disables public directory copying and source maps. The output consists of an HTML page, script, stylesheet, shield and dependency notices. The artifact check counts files and checks for common operator, network and storage markers. This is a regression check, not proof against arbitrary code changes. Review the imports and the output before publishing.

The static page keeps ten decisions in React memory. Choices cannot update a server, another visitor's state or the local operator console. Its document policy disallows outbound connections and form submission.

## Local operator workflow

```text
Browser → bearer authentication → workspace selection
    ├─ Operator routes → agent, session, policy, incident and approval management
    ├─ Run → schema → fixed case or optional local proposal
    │          ↓
    │      current role + resource + signals + history + limits
    │          ├─ BLOCK → decision and correlated incident
    │          ├─ REQUIRE APPROVAL → bound queue entry
    │          └─ ALLOW → fixture function
    │
    ├─ Approve → validate original event, session, expiry, binding and policy
    │          └─ one permitted synthetic effect and review event
    ├─ MCP review → bounded JSON → static findings only
    └─ Snapshot, replay and exports → verified historical events
                        ↓
              SQLite per workspace
```

## Module boundaries

| Module | Responsibility |
| --- | --- |
| `backend/serve.py`, `app/main.py` | Per-launch operator code, static build, trusted hosts, request limits and router dependencies |
| `app/api/health.py`, `app/storage.py` | Original liveness and in-memory engine probes |
| `app/api/lab.py`, `app/simulation.py` | Agent registration, session lifecycle, synthetic case catalog, simulated effects and demo |
| `app/ollama.py` | Optional fixed loopback adapter. No operator code, user content, records, tools or approvals are sent to the model |
| `app/detection.py`, `app/policy.py` | Signal combination and independent authorization |
| `app/api/controls.py`, `app/mcp.py` | Additional restrictions, approvals, limits, static configuration inspection |
| `app/db.py`, `app/audit.py` | Transactions, chain verification, redacted events and incident correlation |
| `app/api/investigations.py`, `app/reports.py` | Case updates, safe replay, verification and multi-format reporting |
| `frontend/src/App.tsx`, `api.ts` | In-memory operator session, workspace isolation, three-second polling, navigation, download and error handling |
| `Overview.tsx`, `Control.tsx`, `Investigate.tsx` | Dashboard views with shared controls, domain types and derived metrics |

## Local request controls

The launcher issues an eight-hour code and limits concurrency to 32. The lab middleware checks credentials before parsing a request body. The router independently requires operator authentication. POST bodies require a bounded content length of at most 96 KiB. Only the launch and development origins are accepted when an Origin header is present. No cross-origin access is granted. Debug, API schemas and interactive documentation are disabled.

Rolling 60-second budgets are process-wide. Invalid credentials have a separate budget of 20 requests, authenticated traffic has 240, and report, model listing and MCP requests also share a smaller budget of 30. HTTP 429 includes Retry-After. These limits are separate from the agent's configurable policy window. A browser idle lock drops the tab's credentials after 15 minutes. Server restart revokes all copies.

## HTTP contracts

The public GET routes `/api/health/live` and `/api/health/ready` return HTTP 200 for a responding process and successful in-memory query respectively. SQLite failure returns a generic 503. No model is required.

All routes below use the `/api/lab/` prefix and require the operator bearer code. The client includes `X-Workspace: demo` or `local`. Models and MCP review are stateless. POST requests require a bounded body and the client sends JSON. A rejected simulation is a successful evaluation with a BLOCK verdict. Invalid requests use HTTP errors.

| Method | Routes | Effect |
| --- | --- | --- |
| GET | state, models, verify | Workspace snapshot, installed supported models, chain status |
| POST | agents, agents/{id} | Register, assign role, suspend, resume or rotate session |
| POST | run, demo | Evaluate a catalog request or run the initial demo exercise |
| POST | controls, policies, scoring, mode | Update limits, restrictive rules, weights, thresholds or proposal source |
| POST | reviews/{id} | Reject or consume one exact approval |
| POST | mcp | Inspect a synthetic JSON string without storing it |
| POST | incidents/open/{event}, incidents/{id} | Open or correlate a case, record notes and change status |
| GET | incidents/{id}/replay | Return recorded rows without dispatch |
| POST | reports/{preview,json,csv,pdf} | Read a snapshot for optional UTC start and end dates |

## Persistence and concurrency

Each write begins an immediate SQLite transaction. A workspace row holds the bounded lab configuration, identities, approvals, mock ticket and incident projections. A separate ordered table holds the event stream. The current head and new events commit together. Reads use independent connections. A model call runs outside the writer lock. A changed session or model invalidates the proposal before evaluation.

Every workspace read verifies the chain against its local head. Each new batch binds a digest of the persisted workspace fields to its last event, excluding the head itself and the computed integrity result. A legacy stream gains that check on its next recorded write. A workspace with no events must match the initial state. Mismatches suppress unverified data and stop writes, replay and downloads. Historical replay reads linked event IDs and related review or status rows. A filtered export includes the full workspace verification result but only the matching rows. An incomplete slice cannot independently verify the full chain.

The dashboard polls every three seconds while visible and refreshes after actions. A paused monitor freezes its displayed rows. Conditional reads check integrity and approval expiration before comparing the workspace ETag. An unchanged view returns a bodyless HTTP 304 and the client keeps its existing state. Losing connectivity pauses actions. HTTP 401 clears the operator session. Activity charts use request order to show bursts with identical timestamps. Chain checks remain linear in the event count. This design targets small training datasets.
