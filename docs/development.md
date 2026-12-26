# Development record

## Phase 2
The operator registers a fixed synthetic callsign and an explicit role. Session IDs rotate on management actions. The only agent input is a scenario ID. The optional adapter accepts a single matching ID from a supported local model and never sends user files or operator credentials. Simulation is the default. The TypeScript client contract runs against a temporary Uvicorn server and isolated SQLite files.

## Phase 3
Eight weighted signals use normalized text, source, role context and recent history. Scores sum to at most 100. Default bands start at 0, 25, 50 and 75. These are configurable lab heuristics. Test the labeled set with `python -m pytest backend/tests/test_detection.py -s`. The suite includes a missed paraphrase. It is too small for any real-world performance claim. Negation, obfuscation and unfamiliar languages can fool the rules. Only catalog IDs and safe metadata enter history.

## Phase 4
Authorization checks the current registered role and resource, suspension, agent rate, mandatory content signals, aggregate risk and optional restrictions. Overrides can only restrict access. Preview is read-only. Approval is a separate authenticated operation, tied to the original event, session, version and fixed fixture. Approval consumption and effects share a SQLite transaction. The static MCP profile allows only sample reads and inventory searches under a synthetic root. It rejects oversized, deeply nested invalid and duplicate-key JSON. No MCP process is created.

## Phase 5
Each serialized mutation holds a SQLite write transaction. Events contain UTC timestamps and sorted compact UTF-8 JSON hashed with SHA-256 including the previous hash. Verification checks the entire workspace chain and local head before writes or replay. A mismatch suppresses event results and prevents further writes. A local head detects event-only truncation but does not protect against coordinated replacement, including rewriting the head or restoring an older database. Retain the JSON export and its head separately in a trusted location for independent comparison. Workspace settings and incident projections are not cryptographically authenticated by this chain.

Incident notes use fixed investigation statements to avoid recording secrets or personal data. Blocked requests open or extend a case for the agent session. Reports count requests separately from operator actions. Range filters include both boundary dates in UTC and show current incident status for cases with matching activity. Integrity always covers the entire chain. CSV contains metadata followed by event records with a JSON detail column.

## Phase 6
One React console now serves all twelve screens, with local operator authentication, isolated demo and local workspaces, a shared typed client and light and dark themes. The launcher builds static assets and serves one loopback origin. Windows stores runtime records under Local AppData by default. The demo is an explicit, one-time batch of ordinary evaluated requests in a fresh demo database. No dashboard metric is seeded directly.

See [verification results and limitations](verification.md) and the [local runbook](../README.md).

## Phase 7

The server now checks workspace fields against the last recorded state, rejects mismatched model proposals, handles ambiguous requests and redacts more credential formats. The UI reuses verified snapshots, pauses hidden-tab polling and keeps event decisions visible on phones. The detector now recognizes requests to treat mandatory controls as optional. The previously missed example became a regression case.

The [acceptance report](phase7.md) records coverage, interactive checks, export validation and outstanding limitations. The Phase 5 description above reflects the earlier audit format.

## Phase 8A

The operator console gained expiring access, an idle lock, bounded request budgets and stronger browser controls. A separate static client compares first-request verdicts without an operator service. The [publication review](phase8a.md) covers screenshots, both builds, container checks and the unresolved dependency advisory.

## Phases 8B and 8C

The public repository includes an MIT license, a contribution guide and read-only CI. The hosted exercise runs the full simulation UI with per-visitor memory databases and a separate API entry point. The static comparison client and local operator console remain available independently. See the [publication results](publication.md).
