# Compatibility Decision: Reproducing the Codex Plugin Workflow at ₹0

**Decision date:** 2026-12-18  
**User constraints:** Claude Free, ChatGPT Free, no paid API, no always-on VM, low-spec Windows laptop, strict ₹0 budget.

## Decision

Do **not** attempt to install the OpenAI Codex plugin for Claude Code under the current constraints. Use Claude's website GitHub integration for read-only independent reviews, and use the existing ChatGPT GitHub connection for implementation, tests and repository updates. Exchange findings through a short user-mediated hand-off.

This is not the same as the reel's live Claude Code + Codex workflow. The honest state is: two browser assistants can inspect the shared repository, but they do not have a direct persistent agent-to-agent channel.

## Why the exact reel workflow is not a fit today

The official Codex plugin for Claude Code (https://github.com/openai/codex-plugin-cc) delegates to a Codex CLI and app server running in the same environment as Claude Code. Its documented requirements include:
- Claude Code installed and authenticated.
- Node.js 18.18 or later.
- Codex CLI installed and authenticated through a ChatGPT subscription (including Free) or an OpenAI API key.
- The same machine/environment must run both tools.

Claude Code's current official quickstart lists a Claude subscription (Pro, Max, Ultra, Team, or Enterprise), a Claude Console account, or a supported cloud-provider account as prerequisites. A normal Claude Free web account alone is not listed as a CLI authentication option.

OpenAI's current Codex plan documentation says Codex is included across plans, including Free, but Codex Cloud is not included with Free or Go. The plugin itself still uses the local Codex CLI rather than a hosted Codex runtime.

Therefore:
- ChatGPT Free can cover the Codex sign-in, subject to usage limits.
- Claude Free website access does not satisfy the documented Claude Code CLI requirement.
- Installing the plugin on a Codespace would move compute off the laptop, but would not remove the Claude Code authentication requirement.
- Using Claude Console/API credentials would introduce usage-based cost and is outside the ₹0 constraint.

## Why GitHub Codespaces is not recommended right now

GitHub personal Free accounts currently include 120 Codespaces core-hours and 15 GB-month storage. Usage stops being free after the included quota is exhausted; without a payment method, GitHub blocks further use until the next billing cycle. A 2-core codespace consumes 2 core-hours per active hour. Codespaces would solve the low-power laptop problem, but it does not make Claude Code Free or remove the need for valid Claude Code authentication.

Official billing documentation: https://docs.github.com/en/billing/concepts/product-billing/github-codespaces

## Recommended zero-cost workflow now

1. Keep using Claude Free at https://claude.ai with the VYPRORA GitHub repository connected for repository-file context.
2. Ask Claude for a read-only independent research or architecture review.
3. Use the existing ChatGPT GitHub connection to implement changes, run available checks through GitHub automation where practical, and record decisions in issues/PRs.
4. Bring only Claude's concise findings back into the ChatGPT project conversation for verification and reconciliation.

### Short Claude prompt

> Review the connected VYPRORA repository as an independent AI-agent reliability and safety researcher. Inspect the actual files and distinguish implemented work from plans. Identify the three most important research/architecture gaps, provide evidence and primary-source links, and propose one falsifiable CPU-friendly experiment. Read-only; do not edit or deploy. Keep the report concise and state uncertainties.

## Revisit only if one of these changes

- The user moves to a Claude plan that officially includes Claude Code, or receives access through an eligible organization/cloud provider.
- A genuinely free supported cloud environment becomes available with Claude Code authentication, with no billing exposure.
- The user explicitly decides to use a paid Anthropic Console/API budget.

## Source links checked

- OpenAI Codex plugin: https://github.com/openai/codex-plugin-cc
- Claude Code quickstart: https://code.claude.com/docs/en/quickstart
- Codex with ChatGPT plans: https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan
- GitHub Codespaces billing: https://docs.github.com/en/billing/concepts/product-billing/github-codespaces

**Status:** Exact reel workflow is not feasible under current plan and hardware constraints without changing the budget or service entitlement. Recommended browser-based collaboration remains feasible with the accounts already available.
