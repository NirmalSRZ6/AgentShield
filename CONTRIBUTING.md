# Contributing to AgentShield

Use a local checkout and the [setup instructions](README.md#run-locally). Work in a focused branch. Explain the behavior you changed, the security boundary it affects and the checks you ran. Keep examples and screenshots synthetic.

## Before opening a pull request

1. Reproduce the issue in a temporary workspace. For a policy change, add a permitted case and a denied case. Verify that the denied request has no simulated effect.
2. Keep operator authorization on the server. Do not add real tools, remote model providers, production data or public access to the local console.
3. If the initial policy changes, run `python backend/demo_catalog.py` with the project interpreter and review every changed decision in the generated catalog.
4. Run the [verification commands](README.md#verify) and Ruff checks on `backend` and `scripts`. Report open advisories even when unrelated to the change. Never add a scan exception to make a build green.
5. Check both themes at desktop and mobile widths for UI changes. Include synthetic screenshots and describe any untested platforms. Inspect the staged diff for credentials and machine-specific paths.

Report security issues privately as described in [SECURITY.md](SECURITY.md). Submit only code or assets you have permission to contribute under the [project license](LICENSE). Preserve required third-party notices.
