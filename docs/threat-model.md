# AgentShield threat model

## Scope

A single operator uses a trusted workstation for local, synthetic exercises. Assets include the operator code, policy settings, integrity of recorded decisions, and the separation of user files from the simulation. The main threats are unauthorized tool proposals, repeated attempts, accidental disclosure, misleading model or document instructions, unsafe configuration and modification of recorded history.

The operator service is unsuitable for public or multi-tenant use. A compromised host account, malicious browser extension, replaced dependency, compromised loopback service or privileged host administrator can undermine this model. No part of this application protects unrelated agents running on the machine.

The separate static simulator assumes every visitor controls their browser. Its entire catalog is public. It has no backend, model access, credentials, mutable shared data or privileged controls. Local tampering can change what a visitor sees. A compromised build or hosting account could change delivered assets. Review the build and headers at release. Requests for assets can consume hosting allowances and appear in provider logs.

## Public service risks

Treat the hosted browser as untrusted. Possession of a visitor credential grants access only to the corresponding temporary simulation. A copied credential can be replayed within its lifetime. A refresh forgets the credential in the tab, while the abandoned database remains eligible for cleanup at expiry. Use **End demo** to invalidate it immediately.

The hosted server does not mount the operator router. It rejects other workspaces, unknown scenarios, foreign origins and extra authority fields. It reviews a fixed MCP fixture and provides no model selection, file upload or user-selected path. Its closed simulation image omits the local AI adapter. The default local launcher remains unsuitable for hosting.

Bounded requests, a single worker and per-visitor limits constrain resource use. Shared quotas can still be exhausted by other visitors. Render may receive network metadata and request paths. Credentials belong only in request headers. Do not submit personal information. The [Pillow dependency advisory](../SECURITY.md) also applies to the hosted package inventory.

## Boundaries and residual risk

| Boundary | Enforced behavior | Important limit |
| --- | --- | --- |
| Browser to backend | The local launcher binds loopback. FastAPI checks trusted hosts and specific origins, limits lab traffic and requires a random bearer code on lab routes. The browser keeps the code in memory and locks after 15 idle minutes. | A person with the code can control both workspaces until restart or eight hours after issue. Locking clears only the client session. A local caller can exhaust shared request budgets. Protect the terminal. |
| Operator to simulated agent | The operator explicitly assigns roles. New identities default to read-only. Requests carry a registered ID and known scenario. Extra authority fields are rejected. | The operator is trusted to manage roles and reviews. There is no separate human identity provider or two-person approval. |
| Catalog to Ollama | Simulation is the default. The adapter uses a fixed loopback URL, disables environment proxies and checks installed supported model tags and remote metadata. The server checks the selected request before inference. A different proposed task is blocked. Matching proposals face a fresh policy check. | A local service may be malicious or misconfigured. Verify model provenance before opting in. The app cannot guarantee what an independent process does. |
| Untrusted text to decision | Normalize text, inspect source and directive combinations, check role, resource and history. Detection and authorization are separate. No external prompt is accepted. | Patterns are English-oriented. Indirect language, obfuscation and ambiguous educational examples can cause errors. The small labeled set cannot establish general protection. |
| Request to simulated tool | Server-side permissions are explicit for every role and resource. Suspended identities, excess requests, hard content rules, high risk and optional blocks stop dispatch. Sensitive operations require human review. | Tool isolation comes from the closed catalog and fixed Python functions within the backend process. Adding real tools would require a new isolation design. |
| Operator to approval | Match event ID, agent, session, role, scenario, arguments, expiry and policy version. Recheck current policy. Consume and record under an immediate write transaction. Reject repeated or stale decisions. | The local clock determines expiry. An attacker controlling the host or database can defeat timing or alter state. |
| Input to MCP reviewer | Only explicitly supplied synthetic JSON is accepted. Check byte limit, server count, duplicate keys and field types. Report only index, category, severity and remediation. | The profile is deliberately narrow. It cannot prove that an MCP server is safe. No commands, paths or URLs from JSON are followed. Never select private files. |
| Incident data to browser and exports | Preset callsigns, fixture IDs, structured notes, generic validation errors and output redaction minimize sensitive data. Reports use fixed fields, escaped PDF text and structured JSON values in CSV. | The app cannot recognize arbitrary secrets. Downloads, terminal history, backups and browser storage remain under operator control. |
| SQLite to investigator | Ordered SHA-256 event chain checked against the stored head before trusted display, dispatch, reports and replay. New commits bind the persisted workspace fields to their final event. An empty stream only accepts initial state. Replay has no execution route. | Existing histories without a workspace digest gain that check on the next recorded write. It cannot establish whether older state was trustworthy. A local attacker can replace the entire database or recompute the history. |

## Scoring and decisions

The default ranges are Low 0–24, Medium 25–49, High 50–74 and Critical 75–100. A finding carries its rule, contribution, aggregate score, timestamp, category, agent, rationale, remediation and decision. The settings form enforces increasing thresholds and positive weights. These are local training heuristics.

Abnormal frequency uses five prior requests in 30 seconds. Repeated denials use two prior blocks in five minutes. Both follow the registered agent across session rotation. The configurable per-minute cap is separate. Denied attempts are recorded and count toward the rolling window. A low score never bypasses a mandatory restriction. A blocked request can have low content risk when suspension, optional policy or rate limits drive the decision.

## Audit verification

The first event references 64 zeroes. Each subsequent record includes its predecessor's digest. Python's hashlib hashes canonical UTF-8 JSON with sorted keys and compact separators, excluding only the event's own hash. Invalid event content, broken links or mismatch with the local head stop writes and withhold event results. Preserve damaged files before investigation.

A local digest provides no independent proof of who generated a record. A trusted external checkpoint is required to detect a coordinated rewrite, full replacement or rollback to an older valid database. Export the full log, retain the last trusted digest and event count separately under independent access control, then compare that prefix when investigating changes. AgentShield sends nothing to an external checkpoint service.
