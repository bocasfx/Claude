# rp

Rodolfo's personal Claude Code skills and agent for development in the
[verily1](https://github.com/verily-src/verily1) monorepo. Deliberately light: it holds personal
preferences and workflows, and defers to verily1's own docs and plugins for everything else.

## Recommended companion plugin

From the verily1 marketplace (add it once with `/plugin marketplace add verily-src/verily1`):

```bash
claude plugin install typescript@verily1
```

The `typescript` plugin applies the
[TypeScript standards](https://github.com/verily-src/verily1/blob/main/docs/languages/node/typescript/index.md)
that `code-conventions` and `testing-conventions` defer to.

## Contents

| Component | Purpose |
| --- | --- |
| `code-conventions` | Personal TS/JS preferences, plus monorepo workflow notes (workspaces, catalog, MUI imports) |
| `testing-conventions` | Personal Jest preferences, and how to run tests per workspace |
| `commits` | verily1 PR title (`type(PHP-123): summary`) and description format, ending in a bare Jira key; no AI attribution |
| `open-pr` | User-invoked: runs per-workspace checks and opens a PR after confirming the draft |
| `review` | Reviews others' PRs; drafts comments, never posts |
| `triple-review` | Reviews a PR with three independent reviewer agents and merges their findings into one verdict weighted by agreement; never posts |
| `team-pr-queue` | Lists the single highest-priority PR waiting on each of five fixed phaf-eng members; read-only |
| `performance-review` | Adds an accomplishment, with links to Slack, Jira, PRs and docs, to Rodolfo's Obsidian performance review note after approval |
| `pinned-messages` | Lists the Slack messages Rodolfo marked with :pushpin:, ranked High/Medium/Low by inferred urgency and age; read-only, needs the Slack connector |
| `write-doc` | Drafts a Spike doc or TDD from a topic or Jira ticket, then creates it as a Google Doc after approval |
| `sancho` (agent) | Delegate coding agent: no git, no PR interaction, reports back |

## Rules that apply everywhere

- Nothing is posted to a pull request without Rodolfo doing it.
- `sancho` writes to git only after Rodolfo approves. A `PreToolUse` hook (`hooks/hooks.json`, `scripts/gate-git-writes.sh`, needs `jq`) prompts for each git or `gh pr`/`gh api` write that agent attempts. Read-only commands and the main session are unaffected.
- No AI attribution in commits or PRs.
