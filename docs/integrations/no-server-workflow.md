# No-Server ChatGPT + Claude Collaboration

**Mode:** GitHub-assisted, browser-only hand-off  
**Cost:** No additional server or API required for the initial workflow.

## Why we are using this mode

The owner does not have an always-on Linux VM and does not want to run a bridge on a low-spec laptop. Therefore, the initial workflow uses GitHub as a shared source of truth:

- ChatGPT in this conversation can inspect and update the VYPRORA repository using the connected GitHub integration.
- Claude's official website GitHub integration can read repository files that the owner explicitly selects.
- The owner passes Claude's written review back into this conversation; ChatGPT can then verify and save accepted findings to GitHub.

This is a manual, user-mediated hand-off. It is not a live agent-to-agent chat, automatic background process, remote MCP connection, or Codex CLI deployment.

## Connect VYPRORA to Claude website

1. Open https://claude.ai and start a chat.
2. Click the **+** button near the lower-left message composer.
3. Select **Add from GitHub**.
4. Sign in to GitHub if prompted. Authorize access only to the VYPRORA repository where GitHub offers repository selection.
5. Search for or paste https://github.com/gopala95970-bot/vyprora and add the repository.
6. In Claude, ask it to inspect the current branch or add the repository as Project knowledge if you want repeat access. Use the Sync control when available to refresh selected project files.

Official instructions: https://support.claude.com/en/articles/10167454-use-the-github-integration

## First independent review prompt

Paste this into Claude after attaching VYPRORA:

> You are an independent research and security reviewer for VYPRORA, an open-source research platform for evaluating AI-agent trust, safety, reliability and human oversight.
>
> Repository: https://github.com/gopala95970-bot/vyprora
>
> Read the selected repository files, especially the README and docs/integrations/three-agent-workflow.md and docs/integrations/codex-bridge-assessment.md (if present).
>
> Do not assume unfinished features exist. Do not modify code or claim that you can write to GitHub through this read integration.
>
> Return a structured independent review with:
> 1. What the project actually contains today.
> 2. The strongest research question and what is measurable.
> 3. Prior art and competing frameworks we must compare against.
> 4. Architecture weaknesses and missing safeguards.
> 5. A prioritized plan for a ₹0, low-compute implementation.
> 6. Falsifiable experiments and metrics.
> 7. Risks, limitations, counterarguments, and claims we must not make.
>
> Cite source URLs, distinguish verified facts from hypotheses, and include publication dates and access dates for current claims. Do not invent sources or results.

## How to return Claude's work

1. Copy Claude's complete review.
2. Paste it into this ChatGPT conversation.
3. ChatGPT will check sources, identify unsupported claims, reconcile disagreements and prepare a reviewed Markdown report.
4. The owner can ask ChatGPT to commit the accepted report to a dedicated VYPRORA branch or issue.
5. Repeat with a new, narrowly scoped task.

## Boundaries

- Do not share GitHub passwords, personal access tokens, OAuth codes, SSH keys or browser session data in chat.
- Prefer granting Claude access only to the VYPRORA repository, not all repositories.
- The GitHub integration documentation describes reading selected files; do not assume Claude can fetch PRs/commit history or write changes through it.
- No Codex CLI is connected in this mode. Codex requires a separate installation and authentication environment. We will revisit it only if a secure hosted execution option becomes available without requiring the owner's laptop.
- Do not claim that the three models are directly connected, continuously collaborating, or independently executing tasks in the background.

## Current status

**Ready for owner action:** attach the VYPRORA repository to Claude using the official GitHub integration.  
**Not required:** Linux VM, Cloudflare Tunnel, local bridge, paid API key, or powerful laptop.
