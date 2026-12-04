---
name: triple-review
description: Reviews a verily1 pull request or branch with three independent reviewer agents and merges their findings into one verdict weighted by agreement. Use when Rodolfo wants a more reliable review than a single pass, or asks for a triple, consensus, or multi-agent review.
argument-hint: "[PR number, URL, or branch]"
---

# Triple review

Three reviewers look at the same change independently, and you combine their output. A finding that several reviewers reach on their own is more trustworthy than one that a single reviewer reports.

This skill extends `rp:review`. Its hard rule, rule sources, and findings format apply unchanged.

## Hard rule

**Never post anything to a pull request**, and tell each reviewer the same. Findings and drafts stay in the conversation.

## Process

1. **Context (you):** as in `rp:review`, run `gh pr view <n> --repo verily-src/verily1 --json number,title,baseRefName,body,url,headRefOid`. Record the base branch, the head SHA, and the changed files. Check that `git diff <base>...HEAD` matches the PR head before briefing anyone.
2. **Spawn three reviewers in one message** so they run in parallel. Use the `general-purpose` agent type, with `model` set to `opus`, `sonnet`, and `fable` (one each) for diversity of judgment. Give all three the same brief (below) and nothing else: no hints, no suspected issues, and no view of each other's output. Independence is the point.
3. **Collect** the three reports. If one fails or returns nothing usable, say so, and treat the result as a two-reviewer verdict with less confidence.
4. **Reconcile** into one list (below), then verify and give the verdict.

## Reviewer brief

Send each reviewer this, filled in:

> Review the change `<base>...<head SHA>` in the verily1 repo checked out here (PR `<url>`; title: `<title>`). You are one of several independent reviewers and will not see the others' work.
>
> Read the diff, then the code it depends on. Judge it against the repo's own rules (`CLAUDE.md`/`AGENTS.md`, lint and test config) and the verily1 TypeScript standards (`docs/languages/node/typescript/`). Look for correctness bugs, broken contracts, missing or weak tests, security issues, and rule violations. Skip anything the formatter, linter, or compiler already checks.
>
> Read-only: do not edit files, commit, push, or post anything to the PR or any issue. Read-only `git` and `gh` are fine. You may run a workspace's `lint`, type-check, or `test` via `pnpm --filter <name> run <script>` (never root `pnpm test`).
>
> Try to disprove each finding before reporting it. Return only findings you can back with a quoted line. For each give: severity (high, med, low, nit), one-line defect and consequence, `path/file.ts:line`, the quoted line, and why you are confident. End with one line on what you checked and found fine.

## Reconcile

Merge findings that describe the same defect at the same place, even when worded differently. Record which reviewers raised each one and use the highest severity any of them gave.

| Agreement | Treatment |
|---|---|
| 3 of 3 | Confirmed. Still re-read the quoted line once. |
| 2 of 3 | Likely. Check the code yourself. Communicate if it does not hold up. |
| 1 of 3 | Unconfirmed. Try to disprove it by reading the code or running a throwaway test. Label it "single reviewer". Delete any temporary test and confirm `git status` is clean. |

If reviewers contradict each other (one says a path is safe, another says it breaks), hand the verification step back to Rodolfo.

## Output

1. **Verdict**, one line, derived from the verified findings:
   - **Request changes**: any verified high, or a verified med on a core path.
   - **Approve with comments**: only verified low, nit, or med on a rare path.
   - **Approve**: nothing verified.
2. **Confidence**: high when all three reports arrived and agree on the verdict, medium when they diverged on a finding but you resolved it, low when only two reports arrived or you could not resolve a disagreement. Give one sentence of reasoning.
3. **Findings table**, numbered and stable for the session, with an added **Votes** column:

| # | Sev | Votes | Finding | Where |
|---|---|---|---|---|
| 1 | high | 3/3 | One-line defect and its consequence | `path/file.ts:42` |

4. **Dropped**: a short list of findings you removed and why (for example "1 reviewer, could not reproduce"), so Rodolfo can see what the filter cut.
5. One line on what was checked and is fine, and one line for what to look at first.

Offer to draft comments for chosen findings using the `rp:review` draft format. Everything stays a draft, and Rodolfo posts it.
