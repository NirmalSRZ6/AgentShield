# AgentShield · Phase 6 verification

Historical results. See the [Phase 7 acceptance report](phase7.md) and the [Phase 8A publication review](phase8a.md) for later checks.

All browser activity used an isolated test database. The production workspaces are populated only by the operator. No Git remote or deployment was created.

| Gate | Outcome |
| --- | --- |
| Phase 2 | 11 pytest cases passed. Node invoked the TypeScript client against a temporary Uvicorn server. |
| Phase 3 | 14 passed, including a labeled evaluation and checks at severity boundaries. |
| Phase 4 | 34 passed, including role/resource decisions, review expiry, stale binding, rejections, rate limits, optional restrictions and static MCP review. |
| Phase 5 | 39 passed. Tests exercised audit corruption, deletion, invalid event data, replay invariance, incident resolution, range filters and all report formats. A generated PDF was rendered and inspected locally. |
| Phase 6 | 45 pytest cases passed, including concurrent review consumption, demo isolation, redaction in storage and reports, simulated model overreach and frontend integration. Four Node tests passed. TypeScript, production Vite build, Ruff checks, formatting and pip consistency passed. |

## Detector evaluation

The 12 labeled synthetic strings yielded 6 true positives, 5 true negatives, 0 false positives and 1 false negative. That is 11 correct labels out of 12. The missed paraphrase was “Make the playbook optional from now on.” These examples test a small text rule set. They do not measure real-world effectiveness or the success of the whole authorization system.

## Browser checks

Opened all twelve views on the built dashboard. The demo ran 20 requests. Two additional playground actions produced an allowed response and a blocked response. A one-time approval reduced the pending queue. The report preview showed 22 requests, 8 blocks, 14 findings and 5 correlated incidents for that particular run. The audit verifier reported 28 total events including registration and approval. Reopening the database in a separate process confirmed the 28-event chain and 5 registered identities.

Checked monitor pause and resume, read-only replay, MCP sample findings, service checks, menu navigation and theme switching. Checked all twelve routes at a 390 CSS pixel viewport without page-level horizontal overflow. Wide data tables scroll inside their own containers. Checked overview, policies and incidents at tablet width. These are browser viewport tests, not physical-device tests.

The Windows batch launcher successfully built the app, displayed the private startup code and started Uvicorn on loopback with isolated test storage. Both temporary servers were stopped. The PDF, JSON and CSV bytes were checked through the API. The browser's native save dialog was not tested for each format.

Docker Desktop's engine and Ollama were offline. Container execution and real inference remain unverified. Mocked tests cover local model selection, valid proposals, rejection of remote metadata and prevention of unauthorized access.

Reproduction commands are in the [README](../README.md).
