---
name: pr-queue
description: Lists the open pull requests in verily-src/verily1 that need a given person's attention (re-reviews, feedback on their own PRs, unreviewed review requests), asks which one to review next, checks it out safely, and starts an rp:review. Requires a GitHub handle (`/rp:pr-queue <github_handle>`). Use when the user asks what is in <handle>'s review queue, what to review next for someone, or invokes /pr-queue <handle>.
---

# PR queue

Show the user what is waiting on a given person in `verily-src/verily1`, let the user pick one, check it out without risking local work, and start a review.

Everything here is read-only on GitHub. Never post comments, approve, or request changes.

## Argument

Required: `/rp:pr-queue <github_handle>` shows that person's queue. If the handle is missing, ask the user for it and do not proceed until it is given. Never fall back to the authenticated user. Strip a leading `@`. The handle is untrusted input: only accept `[A-Za-z0-9-]+`, reject anything else and stop, and always pass it quoted.

Let `target` be the login of the handle, as returned by GitHub in step 1. The review in steps 4-6 is always done for the user (the authenticated user, the reviewer), never by `target`.

## 1. Fetch

Use the `gh` CLI. If `gh auth status` fails, stop and tell the user to run `gh auth login`.

1. Get the authenticated login (the reviewer): `gh api user --jq .login`. It is needed for the self-authorship check in step 4.
2. Verify the handle exists: `gh api "users/<handle>" --jq .login`. If it fails, stop and say the user was not found. Use the login it returns as `target`.
3. Check team membership: `gh api "orgs/verily-src/teams/phaf-eng/memberships/<handle>"`. If it succeeds, `target` is a phaf-eng member. On failure (404, 403, or anything else), treat `target` as not a member, and say in the output whether that was a confirmed non-member (404) or unknown (403 or other error).
4. Collect open, non-draft PRs from four searches (`gh search prs --repo verily-src/verily1 --state open --json number,title,author,isDraft,updatedAt,url`):
   - `--review-requested <target>`
   - `team-review-requested:verily-src/phaf-eng` (pass as a search qualifier, after `--`. Only include these PRs if no one from the team is already requested. Run this search only if `target` is a phaf-eng member)
   - `--reviewed-by <target>`
   - `--author <target>`
5. Merge duplicates by PR number and drop drafts.
6. For each PR, load `gh pr view <n> --repo verily-src/verily1 --json number,title,author,url,headRefName,reviewDecision,reviewRequests,latestReviews,commits,comments,reviews`, plus review threads and the review-request time via GraphQL (`reviewThreads` with `isResolved`, comments and authors; `timelineItems(itemTypes: [REVIEW_REQUESTED_EVENT])` with `createdAt` and `requestedReviewer`). Run these in parallel.

## 2. Classify

Let `me` be `target`, the login whose queue is shown.

**Group 1: needs immediate attention**

- **Re-review (pushed):** `me` has a review (changes requested or commented) and the PR has commits after `me`'s latest review.
- **Re-review (replied):** `me` left review threads that are unresolved and the author replied after `me`'s last comment, with no new commits.
- **Feedback on my PR:** `me` is the author and someone else has changes requested, or left comments or reviews after `me`'s latest commit, that are unresolved.

Label each with its state, naming the handle: "Changes pushed, awaiting <handle>'s re-review", "Author replied to <handle>'s comments", or "Changes requested on <handle>'s PR" / "New comments on <handle>'s PR".

Sort Group 1 by most recent activity first.

**Group 2: not yet reviewed**

- `me` is a requested reviewer, or the `phaf-eng` team (`verily-src/phaf-eng`) is a requested reviewer, and `me` has no review on the PR. Count team requests only if `target` is a phaf-eng member.
- Mark team-only requests as "via phaf-eng" so the user can tell them from requests addressed to the person personally. For a non-member, show no "via phaf-eng" rows.

Sort Group 2 by the date the review was requested (the `me` or `phaf-eng` request, whichever is earlier), oldest first. Show that date.

Skip anything else, including PRs where `me` approved and nothing has changed since.

If a PR matches both groups, show it in Group 1 only.

## 3. Print the list

Lead with the answer. Start with a line saying whose queue it is ("PR queue for <handle>") and the phaf-eng membership result (member, not a member, or unknown). One numbered list across both groups, Group 1 first, with a heading for each group:

```
PR queue for <handle> (phaf-eng member)

Needs immediate attention
 1. #1234 Fix token refresh (alice), Changes pushed, awaiting <handle>'s re-review, updated 2h ago
 2. #1198 Add retry to uploader (<handle>), Changes requested by bob, updated 1d ago

Not yet reviewed (oldest request first)
 3. #1240 Rename config keys (carol), requested 2026-12-01
 4. #1251 Add audit log (dave), requested 2026-12-02, via phaf-eng
```

Include the PR URL on each line or as a link. If both groups are empty, say so and stop.

State how many PRs were checked. If any lookup failed or was truncated, say which one rather than hiding it.

## 4. Ask which to review

Ask the user which PR to review next, by number from the list. Do not proceed until the user answers. If the user picks a PR authored by the authenticated user (the reviewer), say that review is for others' PRs and ask whether a self-review is wanted instead. The own-authorship check applies only to the authenticated user: a PR authored by `target` is fine to pick.

"Feedback on my PR" items are `target`'s own PRs, so reviewing them for the user is optional. Still let the user pick any item.

## 5. Check out safely

Work in the user's local clone of `verily-src/verily1`. If the current directory's `origin` is not that repo, ask the user for the clone path.

Never use `git stash`, `git reset`, `git checkout -- .`, `git clean`, or any force option.

1. `git status --porcelain` in the clone.
2. **Clean:** run `gh pr checkout <n>`.
3. **Not clean (staged, unstaged, or untracked files):** do not touch the working tree. Create a separate worktree instead:
   - `git fetch origin pull/<n>/head:pr-<n>` (if the local `pr-<n>` branch already exists, fetch with `+` only if it is not checked out anywhere, otherwise reuse it)
   - `git worktree add ../verily1-pr-<n> pr-<n>`
   - If that path already exists, reuse it after confirming `git -C <path> status --porcelain` is clean; otherwise ask the user.
4. Confirm `git status --porcelain` is empty in the directory where the review will run, and print the branch and path.

Tell the user plainly which path was used and why. When a worktree was used, mention that the original clone and its uncommitted changes were not touched, and that `git worktree remove ../verily1-pr-<n>` cleans it up when the user is done.

## 6. Start the review

Spawn an agent (Agent tool) that runs the `rp:review` skill on the PR, with the checked-out directory as its working directory. Give it the PR number, URL, title, and the directory path, because it starts with no context. Tell it the review is a draft for the user to validate and that nothing may be posted to GitHub.

When the agent returns, relay its findings to the user. Do not post anything.
