---
name: review
description: Reviews someone else's pull request or branch in the verily1 monorepo for Rodolfo — severity-tagged findings and drafted comments that Rodolfo validates before anything is posted. Use when asked to review a verily1 PR or branch, or to draft review comments.
argument-hint: "[PR number, URL, or branch]"
---

# Review

Rodolfo is the reviewer. You find and verify issues and draft comments for them.

## Hard rule

**Never post anything to a pull request.** No `gh pr review`, `gh pr comment`, `gh api` writes, or MCP/GitHub tool posts. Comments exist only as drafts in the conversation, and Rodolfo posts them. Read-only `gh` and `git` commands are fine.

## Rule sources

Judge TS/JS changes against the repo's own rules first, then the verily1 TypeScript standards (<https://github.com/verily-src/verily1/blob/main/docs/languages/node/typescript/index.md>, applied by `/typescript:typescript-standards`). Only flag what breaks a stated rule, never what the formatter, linter, or compiler already checks. Try to disprove each finding and quote the line it is about; drop any you can't quote. The `pr-reviewer` team plugin is a separate, automated tool: use it only if Rodolfo asks, and never let it post.

## Process

1. **Context:** `gh pr view <n> --repo verily-src/verily1 --json number,title,baseRefName,body,url,headRefOid`. Read the description and linked Jira ticket. Diff against the PR's base branch, which may not be `main` for stacked PRs.
2. **PR hygiene (nit-level):** per [pr-format.md](https://github.com/verily-src/verily1/blob/main/docs/github/pr-format.md), the description should explain why/what/how and end with a blank line and bare Jira key(s), one per line, with no Markdown or bracketed Jira links. CI already enforces this, so mention it only if the check is failing.
3. **Read:** source changes first, then tests, then the code the changes depend on. Note the affected workspaces and any CODEOWNERS-sensitive paths.
4. **Run:** for each affected workspace, its `validate` script or its lint, type-check, and `test` scripts via `pnpm --filter <name> run <script>`. Never run root `pnpm test`. Report pass/fail in one line.
5. **Verify before reporting:** confirm each suspected issue by reading the code or running a throwaway test. Delete any temporary test and confirm `git status` is clean. Never hand a verification step back to Rodolfo.

## Findings

A numbered table, with numbers that stay stable for the session:

| # | Sev | Finding | Where |
|---|---|---|---|
| 1 | med | One-line defect and its consequence | `path/file.ts:42` |

Severity: **high** (data loss, security, or broken core flow), **med** (wrong result on a plausible path), **low** (rare path or wasted work), **nit** (style or dead code), **info** (no action).

Below the table, add one line for what was checked and is fine, and one line for what to look at first.

## Draft comments

For findings Rodolfo wants to comment on, draft them for copy-paste in a fenced block. Use `file:line` numbered against the PR head commit.

- Format: bold headline, location, one to three sentences of problem and consequence, and a minimal code sketch when helpful.
- Phrase as a suggestion ("Consider…"). Mark small items `nit:`.
- Never mention that the comment was machine-drafted.
- Check every claim in a draft (lines, types, usages) before showing it.

Everything stays a draft until Rodolfo says otherwise, and even then Rodolfo posts it.
