---
name: open-pr
description: Opens a pull request in the verily1 monorepo for the current branch with gh, with a short description that ends in a Jira key, after Rodolfo confirms the draft. Run only when the user explicitly invokes it.
disable-model-invocation: true
argument-hint: "[notes, e.g. 'draft', 'base: release/x', 'checks done', 'PHP-123']"
---

# Open PR (verily1)

Opening a PR is visible to others, so nothing is created until Rodolfo approves the exact title and body. Rules: [pr-format.md](https://github.com/verily-src/verily1/blob/main/docs/github/pr-format.md), [life-of-a-pr.md](https://github.com/verily-src/verily1/blob/main/docs/github/life-of-a-pr.md). Use the `commits` skill for the title and description format.

## 1. Preflight

Stop at the first problem and say what to do.

1. `gh auth status` works for `github.com` with access to `verily-src/verily1`. If it doesn't, say which account it found and stop.
2. `git status --porcelain` is clean. If not, list the changes, say they won't be in the PR, and ask whether to continue. Never stash, commit, or discard.
3. The branch isn't `main` and has commits ahead of the base (the argument's `base:`, else `main`).
4. No PR already exists for the branch (`gh pr view`). If one does, stop and offer to update its description.
5. If the branch isn't pushed or is behind local, ask before `git push -u origin HEAD`. Never force-push.
6. A Jira key is known (argument, branch name, or commits). If not, ask. The description can't be valid without one.
7. Size: if the diff is large, say so and suggest splitting. PRs should be the smallest complete change.

## 2. Checks

Unless the argument says they're done, run the checks for the **affected workspaces only**, once, never in watch mode:

- Find each workspace (nearest `package.json` above each changed file). Never run root `pnpm test`: it fails by design.
- Run its `validate` script if it defines one. Otherwise run its format check, lint, type-check, and `test` scripts: `pnpm --filter <workspace-name> run <script>`.
- For non-JS workspaces (Go, Python), use that component's own documented commands.
- Report one line per command. On failure, show the relevant output and stop.

## 3. Description

Short and concise, in the verily1 format: why, what, how, and anything a reviewer should know, then a blank line and the Jira key(s), one per line.

- No filler, emojis, or AI attribution. Don't restate the diff.
- No Markdown links or bracketed text for Jira keys.
- List what ran under testing only if it adds information.
- Flag breaking changes, migrations, config changes, and follow-ups.
- Device documentation changes need the extra fields from `pr-format.md`.
- Ground every claim in the commits and diff (`git diff main...HEAD`).

The title follows the `commits` skill.

## 4. Confirm and open

Show title, `base ← head`, draft or ready, and the full body. After approval, pass the body on stdin:

```sh
gh pr create --repo verily-src/verily1 --base <base> --head <branch> --title "<title>" --body-file - [--draft] <<'BODY'
<body>
BODY
```

Reply with the PR URL only. Don't add reviewers, labels, or assignees unless asked: CODEOWNERS auto-assigns reviewers.
