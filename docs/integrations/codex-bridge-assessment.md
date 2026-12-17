# Codex Bridge Integration Assessment

**Candidate:** [jonwadsworth/codex-bridge](https://github.com/jonwadsworth/codex-bridge)  
**Assessment status:** Preliminary source inspection; not approved for deployment.

## Intended fit

The project describes a self-hosted remote MCP service for claude.ai. Claude can submit a task to Codex CLI, poll job status, retrieve the result, and cancel a running task. Codex authenticates separately with the owner's ChatGPT account or an API key. This does **not** connect Claude to the exact ChatGPT browser conversation.

## Observed source structure

The inspected upstream tree includes:

- Python FastMCP server exposing `codex_delegate`, `codex_status`, `codex_result`, and `codex_cancel`.
- SQLite-backed job and OAuth state.
- A setup script targeting Ubuntu/Debian, installing tools, configuring a systemd service, and asking for a public domain and working-directory allowlist.
- A service unit and Cloudflare Tunnel / reverse-proxy instructions.

## Preliminary risks and gaps

These are observations from a limited review, not a full security audit:

1. The supplied systemd service does not declare a dedicated unprivileged `User=`; a default systemd system service can therefore run with excessive privileges.
2. The installation script performs system-level changes and installs software. Do not run it blindly.
3. The inspected repository tree did not show an automated test suite or a repository licence file. Confirm the current upstream state and reuse permissions before copying or redistributing code.
4. The bridge exposes a model-driven process execution surface. A configured working-directory allowlist and Codex sandbox are necessary but not sufficient security controls.
5. OAuth, login handling, host-header validation, token persistence, rate limiting, audit logging, process lifecycle, and data retention need a full review.
6. The default setup expects an always-on Linux host, public HTTPS endpoint, and user-managed domain/tunnel configuration. A laptop-only local server is not reachable by Claude's cloud connector unless securely exposed through a tunnel, and will be unavailable when the laptop is off.

## Minimum hardening gate

Before deployment:

- Pin and review a specific upstream commit; verify its licence and dependency provenance.
- Run it as a dedicated non-root OS account.
- Create a dedicated, empty workspace containing only VYPRORA; never allowlist the user's home directory.
- Start in Codex read-only mode for research. Enable workspace writes only for approved branch-specific tasks.
- Keep the MCP service bound to loopback behind TLS; require authentication; configure a strong generated password and rotate it if exposed.
- Use Cloudflare Tunnel only after confirming the correct Cloudflare account, zone/domain, and tunnel permissions. Do not modify unrelated workers, DNS, or tunnels.
- Add login throttling, job limits, log redaction, audit records, retention policy, backup/recovery, and automated tests.
- Verify cancellation, path traversal rejection, unauthorized access, expired/revoked tokens, concurrency limits, and safe restart behavior.
- Keep Codex credentials and all tunnel/OAuth secrets out of Git and chat.
- Perform an end-to-end test with a harmless read-only task before granting write access.

## Required deployment inputs

The owner must provision or confirm an always-on Ubuntu/Debian host with SSH or console access. No host, tunnel, credential, or public URL is assumed to exist. Complete account sign-in and secret entry directly on the host or official provider page, never by sharing credentials in chat.

## Go / no-go

**Current decision: NO-GO for installation; GO for continued assessment and preparing the deployment workspace.**

Reason: the integration is technically plausible, but the host and public endpoint are not yet established, and the candidate needs further security and licence review. Prefer hardening or implementing a minimal bridge in VYPRORA over blindly running the upstream root installer.
