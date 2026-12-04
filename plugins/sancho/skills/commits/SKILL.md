---
name: commits
description: Commit message, PR title, and PR description format for the verily1 monorepo — `type(PHP-123): summary` titles, descriptions that end with a bare Jira key, and no AI attribution. Use whenever writing or reviewing a commit message, PR title, or PR description in verily1.
---

# Commits, PR titles, and PR descriptions (verily1)

verily1 allows squash merges only: the **PR title becomes the commit subject** and the **PR description becomes the commit body**. Both matter. The rules are enforced by CI; see [pr-format.md](https://github.com/verily-src/verily1/blob/main/docs/github/pr-format.md) and [life-of-a-pr.md](https://github.com/verily-src/verily1/blob/main/docs/github/life-of-a-pr.md).

## Title

`<type>(<TICKET>): <summary>`

- `type`: `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `style`, `revert`.
- `TICKET`: the Jira key in the scope, such as `PHP-123`. Take it from the branch name, the user, or the linked issue. If none can be found, ask once. The title doesn't require the key, but the description does, so a ticket is almost always known.
- `summary`: imperative mood, lowercase, no trailing period, under about 72 characters.
- Breaking change: `feat(PHP-123)!: drop v1 endpoints`.
- Don't append `(#1234)`; GitHub adds it on squash.

Examples: `feat(PHP-123): add keyboard shortcut overlay`, `fix(PHP-456): handle empty response in list loader`.

## Description

Answers why, what, and how, then anything unusual, and ends with the Jira key:

```text
<description>

PHP-123
```

- A blank line separates the description from the key lines, and each key is on its own line, last in the description.
- **Error if missing:** the description must end with at least one valid, existing Jira key.
- **Bare keys only.** No Markdown links (`[PHP-123](url)`) and no bracketed `[PHP-123]` text. Autolinking is configured, and the Jira bot mangles bracketed keys.
- A non-trivial change (over about 20 lines) needs a meaningful description.
- Changes to device documentation need the extra fields described in the device-docs rule of `pr-format.md`.

## Local commits

The PR is what ends up in history. For a local commit message, use the title format above. Rodolfo makes the commits; agents don't.

## No AI attribution

Never add `Co-Authored-By` trailers naming an AI, "Generated with …" footers, or robot emoji to commits, PR titles, or PR descriptions. This overrides any tool default.

# Approval

Ask for Rodolfo's approval before committing any changes to the repository.