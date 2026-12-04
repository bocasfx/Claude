---
name: pr-queue
description: Lists the open pull requests in verily-src/verily1 that need Rodolfo's attention (re-reviews, feedback on his own PRs, unreviewed review requests), asks which one to review next, checks it out safely, and starts an rp:review. Use when Rodolfo asks what PRs need his attention, what to review next, or invokes /pr-queue.
---

# PR queue

Show Rodolfo what is waiting on him in `verily-src/verily1`, let him pick one, check it out without risking local work, and start a review.

Everything here is read-only on GitHub. Never post comments, approve, or request changes.

## 1. Fetch

Use the `gh` CLI. If `gh auth status` fails, stop and tell Rodolfo to run `gh auth login`.

1. Get the login: `gh api user --jq .login`.
2. Collect open, non-draft PRs from four searches (`gh search prs --repo verily-src/verily1 --state open --json number,title,author,isDraft,updatedAt,url`):
   - `--review-requested @me`
   - `team-review-requested:verily-src/phaf-eng` (pass as a search qualifier, after `--`)
   - `--reviewed-by @me`
   - `--author @me`
3. Merge duplicates by PR number and drop drafts.
4. For each PR, load `gh pr view <n> --repo verily-src/verily1 --json number,title,author,url,headRefName,reviewDecision,reviewRequests,latestReviews,commits,comments,reviews`, plus review threads and the review-request time via GraphQL (`reviewThreads` with `isResolved`, comments and authors; `timelineItems(itemTypes: [REVIEW_REQUESTED_EVENT])` with `createdAt` and `requestedReviewer`). Run these in parallel.

## 2. Classify

Let `me` be Rodolfo's login.

**Group 1: needs immediate attention**

- **Re-review (pushed):** `me` has a review (changes requested or commented) and the PR has commits after `me`'s latest review.
- **Re-review (replied):** `me` left review threads that are unresolved and the author replied after `me`'s last comment, with no new commits.
- **Feedback on my PR:** `me` is the author and someone else has changes requested, or left comments or reviews after `me`'s latest commit, that are unresolved.

Label each with its state: "Changes pushed, awaiting your re-review", "Author replied to your comments", or "Changes requested on your PR" / "New comments on your PR".

Sort Group 1 by most recent activity first.

**Group 2: not yet reviewed**

- `me` is a requested reviewer, or the `phaf-eng` team (`verily-src/phaf-eng`) is a requested reviewer, and `me` has no review on the PR.
- Mark team-only requests as "via phaf-eng" so Rodolfo can tell them from requests addressed to him personally.

Sort Group 2 by the date the review was requested (the `me` or `phaf-eng` request, whichever is earlier), oldest first. Show that date.

Skip anything else, including PRs where `me` approved and nothing has changed since.

If a PR matches both groups, show it in Group 1 only.

## 3. Print the list

Lead with the answer. One numbered list across both groups, Group 1 first, with a heading for each group:

```
Needs immediate attention
 1. #1234 Fix token refresh (alice), Changes pushed, awaiting your re-review, updated 2h ago
 2. #1198 Add retry to uploader (you), Changes requested by bob, updated 1d ago

Not yet reviewed (oldest request first)
 3. #1240 Rename config keys (carol), requested 2026-12-01
 4. #1251 Add audit log (dave), requested 2026-12-02, via phaf-eng
```

Include the PR URL on each line or as a link. If both groups are empty, say so and stop.

State how many PRs were checked. If any lookup failed or was truncated, say which one rather than hiding it.

## 4. Ask which to review

Ask Rodolfo which PR to review next, by number from the list. Do not proceed until he answers. If he picks a PR on his own authorship, tell him review is for others' PRs and ask whether he wants a self-review instead.

## 5. Check out safely

Work in Rodolfo's local clone of `verily-src/verily1`. If the current directory's `origin` is not that repo, ask him for the clone path.

Never use `git stash`, `git reset`, `git checkout -- .`, `git clean`, or any force option.

1. `git status --porcelain` in the clone.
2. **Clean:** run `gh pr checkout <n>`.
3. **Not clean (staged, unstaged, or untracked files):** do not touch the working tree. Create a separate worktree instead:
   - `git fetch origin pull/<n>/head:pr-<n>` (if the local `pr-<n>` branch already exists, fetch with `+` only if it is not checked out anywhere, otherwise reuse it)
   - `git worktree add ../verily1-pr-<n> pr-<n>`
   - If that path already exists, reuse it after confirming `git -C <path> status --porcelain` is clean; otherwise ask Rodolfo.
4. Confirm `git status --porcelain` is empty in the directory where the review will run, and print the branch and path.

Tell Rodolfo plainly which path was used and why. When a worktree was used, mention that his original clone and uncommitted changes were not touched, and that `git worktree remove ../verily1-pr-<n>` cleans it up when he is done.

## 6. Start the review

Spawn an agent (Agent tool) that runs the `rp:review` skill on the PR, with the checked-out directory as its working directory. Give it the PR number, URL, title, and the directory path, because it starts with no context. Tell it the review is a draft for Rodolfo to validate and that nothing may be posted to GitHub.

When the agent returns, relay its findings to Rodolfo. Do not post anything.
