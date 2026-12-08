---
name: team-pr-queue
description: Lists, for a fixed list of five verily-src/phaf-eng members (not the whole team), the single highest-priority open pull request in verily-src/verily1 that needs that person's attention (re-review, feedback on their own PR, or an unreviewed review request) and has been waiting at least a day, then ends with a ready-to-send message for the team. Takes no arguments. Use when the user asks what the team is waiting on, who needs a review, what is in the phaf-eng queue, or invokes /team-pr-queue.
---

# Team PR queue

Show, for each of a fixed list of five `verily-src/phaf-eng` members (not every member of the team), the one PR in `verily-src/verily1` that most needs that person's attention, counting only PRs waiting at least a day. For anyone's full queue, `rp:pr-queue <handle>` is the tool. The output ends with a short team message the user can paste into the team channel.

## Members shown

ArmanNVerily, ypchang-verily, K3vin-Weng, rodolfo-verily, S-GHub

This list is deliberately fixed; edit it here to add or remove people. No one else on `phaf-eng` (including future members) may appear anywhere in the output, including the "Nothing waiting" line and the member count.

Everything here is read-only on GitHub. Never post comments, approve, request changes, check out branches, or start reviews. Never post to Slack or anywhere else: the team message is only printed for the user to send.

## Criteria

These are the same criteria as `rp:pr-queue` (see its step 2 for the full wording), applied per listed member, with `me` being that member, except that the own-PR feedback rule is deliberately stricter than pr-queue's wording:

- **`me`'s latest review:** `me`'s most recent non-pending review of any state, taken from `reviews` ordered by `submittedAt` (do not use `latestReviews` for this). An approval supersedes earlier reviews.
- **Group 1, needs immediate attention:** re-review (pushed: `me`'s latest review is `CHANGES_REQUESTED` or `COMMENTED` and commits came after its `submittedAt`), re-review (replied: `me`'s latest review is `CHANGES_REQUESTED` or `COMMENTED`, `me`'s unresolved threads got an author reply, no new commits), or feedback on `me`'s own PR, which counts only when one of these holds:
  1. A non-bot reviewer other than `me` has `CHANGES_REQUESTED` as their latest review (`latestReviews`).
  2. At least one review thread is unresolved and its last comment was written by a human other than `me` (the thread is waiting on `me`). Activity time is the time of that last comment.

  Not counted: bot authors (login ending in `[bot]`), top-level PR comments, `COMMENTED` review bodies with no unresolved thread, and resolved threads.
- **Group 2, not yet reviewed:** `me` is a requested reviewer, or a team `me` belongs to (`phaf-eng` or any other org team in `me`'s teams, see Fetch step 4) is, and `me` has no non-pending review on the PR. Requests made only through a team are marked "via <team slug>" (e.g. "via phaf-eng", "via design-system-eng"). A member is requested "via team T" when T is a requested reviewer and `me` is not personally requested, or when `me`'s personal request is auto-assigned from T (next bullet).
  - **Auto-assigned personal requests:** GitHub's team review auto-assignment turns a request to a team into requests to individual members and drops the team from the current `reviewRequests`, so such a member looks personally requested. `me`'s personal request counts as "via team T" (not personal) when its `ReviewRequestedEvent` `createdAt` is within 5 seconds of a `ReviewRequestedEvent` for a team T that `me` belongs to (compare the team event's slug with `me`'s team slugs from Fetch step 4). If several teams match, the request is via all of them. A personal request with no such nearby team event is genuinely personal. This is an inference from timing, because GitHub does not flag auto-assigned requests. Example: on PR 151675, the requests to a member were created within 2 seconds of the requests to teams `verily1-admin-npm` and `phaf-eng`, both of which the member belongs to, so the request is via both teams, and approvals by other members of either team make the PR skippable.
  - **One team approval is enough:** when a team is asked to review, one approval from any member of that team is enough. If `me` is requested only through teams (a team request or an auto-assigned personal request, not a genuinely personal one), skip the PR when, for any team T that applies to `me`, at least one other member of T has `APPROVED` as their latest non-pending review (same definition as `me`'s latest review, from `reviews`, so an approval later superseded by that person's changes-requested review does not count). If `me` is genuinely personally requested (alone or together with a team), the PR still counts even when a team member approved. A team member who requested changes is covered by the Group 1 re-review rules, so nothing new is needed for that case.
    - For `phaf-eng`, the approver must be one of the other members in "Members shown": approvals by `phaf-eng` members who are not shown do not count. This is deliberately limited to the five shown members.
    - For any other team T, the approver can be any member of T, not only the five shown. Membership is checked with the approver-teams lookup in Fetch step 7.
  - **Ignore a team when another member is personally requested:** when `me` is requested only through team T (a pending team request, `me` not personally requested), ignore T if at least one other member of T is personally requested on the PR (a user entry other than `me` in the current `reviewRequests`), because the team already delegated the PR to that person. If every team that applies to `me` is ignored this way, the PR does not qualify for `me`. This applies to any team T that `me` belongs to, including `phaf-eng`.
    - For `phaf-eng`, use the whole-team list from Fetch step 2, which must cover the whole team, not just the five shown members.
    - For any other team T, check each personally requested user's membership with the same teams lookup as Fetch steps 4 and 7.
    - It does not apply to `me`'s own auto-assigned request (the 5-second rule above): there `me` is the one the team delegated to, so it still counts via T.
    - Example: dependabot PR 145421 requested teams `verily1-admin-npm`, `protocol-digitizer-dev` and `phaf-eng` and, individually, AlexJSully (a member of `verily1-admin-npm`) and NavidZ (a member of `phaf-eng`), most likely from GitHub's team auto-assignment. Other members of those teams who were not personally requested do not get the PR, because the teams already delegated it.
- **Waiting at least 24 hours:** an item qualifies only if it has been waiting 24 hours or more (plain elapsed time, not working days). For Group 2, waiting time runs from the earliest relevant review request (the member's own, or any team request that applies to them, whichever is earlier; an auto-assigned request counts as both), so a PR whose review was requested less than 24 hours ago is not shown. For Group 1, it runs from the item's activity time (when changes were pushed, the author replied, changes were requested, or the last unanswered comment was written).
- A PR matching both groups counts as Group 1 only. Anything else is skipped, including PRs where `me`'s latest review is `APPROVED` or dismissed (even with later commits or older changes-requested reviews).

## 1. Fetch

Use GraphQL through `gh api graphql -f query=...`, batching with aliases, so the whole fetch takes a handful of requests (one `gh search prs` call per member per search type, plus per-PR calls, hits the secondary rate limit).

1. If `gh auth status` fails, stop and tell the user to run `gh auth login`.
2. Get the full team members: `gh api "orgs/verily-src/teams/phaf-eng/members" --paginate --jq '.[].login'`. If it fails (403, 404, anything else), stop and say so plainly with the error. Never guess members. Use the list only for two things:
   - Confirm each handle in "Members shown" is still on the team (case-insensitive). Report plainly any listed handle that is not, and skip it (do not silently drop it); it is not counted in N below.
   - The rule to ignore a team request when someone from that team is already personally requested (criteria; step 5). It applies to every team; for `phaf-eng` it uses this whole-team list, which must cover the whole team, not just the five. Never narrow it to "Members shown".
3. The listed handles are fixed and match `[A-Za-z0-9-]+`. Never put any other login into a query.
4. **Member teams.** For each confirmed listed member, get their org teams, all five in one request with one aliased field per member:

   ```graphql
   query { organization(login: "verily-src") {
     m0: teams(userLogins: ["<m>"], first: 100) { totalCount pageInfo { hasNextPage } nodes { slug } }
   } }
   ```

   If `hasNextPage` is true for a member, report that member's team list as truncated. The distinct slugs across the five members feed the extra searches in step 5 and decide which team requests apply to each member (step 9).
5. **Stage A, candidates (numbers only).** For each confirmed listed member (only the five) add three aliased searches, plus one for `phaf-eng` and one for each other distinct team slug from step 4:

   ```graphql
   s0rr: search(query: "repo:verily-src/verily1 is:pr is:open draft:false review-requested:<m>", type: ISSUE, first: 100) {
     issueCount
     nodes { ... on PullRequest { number } }
   }
   ```

   The qualifier is `review-requested:<m>`, `reviewed-by:<m>`, or `author:<m>` per member, and once per team `team-review-requested:verily-src/<slug>` (`phaf-eng` plus each other slug from step 4, deduplicated; never per member). The ignore-a-team rule (criteria) applies to every team: for `phaf-eng` it uses the whole-team list from step 2 (not only the five), and for other teams it is applied in Classify using step 7. Alias names must be unique (e.g. `s<index><rr|rb|au>`, `t<index>`). Send at most 6 searches per request (a request with about 22 once returned HTTP 502), so 16 searches take 3 requests (the extra team searches are batched the same way). If any `issueCount` exceeds 100, report that search as truncated. Union the numbers.
6. **Stage B, detail.** Fetch each candidate once (not per member), at most 10 PRs per request, as aliased fields under one repository:

   ```graphql
   query { repository(owner: "verily-src", name: "verily1") {
     p123: pullRequest(number: 123) {
       number title url isDraft author { login } reviewDecision
       reviewRequests(first: 100) { nodes { requestedReviewer { ... on User { login } ... on Team { slug organization { login } } } } }
       latestReviews(first: 100) { nodes { author { login } state submittedAt } }
       reviews(last: 100) { nodes { author { login } state submittedAt } }
       commits(last: 1) { nodes { commit { committedDate } } }
       reviewThreads(first: 100) { nodes { isResolved comments(first: 30) { nodes { author { login } createdAt } } } }
       timelineItems(itemTypes: [REVIEW_REQUESTED_EVENT], first: 100) { nodes { ... on ReviewRequestedEvent { createdAt requestedReviewer { ... on User { login } ... on Team { slug organization { login } } } } } }
     }
   } }
   ```

   Top-level `comments` are not fetched (the criteria do not use them), and only the last commit date is needed. `reviews` is required: it gives each member's latest review. Drafts should not appear (the search excludes them); drop any with `isDraft` true. The timeline (`first: 100`) is needed for the 5-second auto-assignment rule; a PR with 100 or more request events is reported as truncated. Build a map of PR number to detail, remembering which searches each member matched.
7. **Approver and requester teams.** Only for PRs where a listed member is requested solely via a team T other than `phaf-eng`, or has a personal request that is auto-assigned from such a team (5-second rule in the criteria), collect two sets of logins:
   - Approvers: distinct logins whose latest non-pending review on that PR is `APPROVED`.
   - Requesters: distinct logins personally requested in the current `reviewRequests` (user entries other than the listed member), only when the listed member has a team-only request (not auto-assigned) via T. They are needed for the ignore-a-team rule.

   Look up their teams with the same pattern as step 4 (aliased fields `a0: teams(userLogins: ["<login>"], first: 100) { nodes { slug } }`, at most 20 per request). A login counts as a member of T if T's slug is in their teams. Logins must come from GitHub reviewer data and match `[A-Za-z0-9-]+` first; skip any that do not (e.g. bots like `github-actions`). Never put any other string into a query. Do not fetch full team rosters (some teams have 180+ members).
8. **Truncation and errors.** If a PR has 100 or more reviews, threads, or review-request events, or a thread has 30 or more comments, report that PR as truncated rather than silently trusting it. On HTTP 502/5xx, retry up to twice with a short wait (about 10s, then 20s). On a rate-limit error, stop and tell the user rather than hammering. If a request still fails, say which PRs or searches are missing.
9. **Normalise reviewers.** GraphQL team slugs come without the org, so a requested team is identified as `<org>/<slug>` (from `organization.login`). A request via team T applies to a member only if T is in that member's teams (step 4). A `requestedReviewer` with `login` is a user. For the 5-second rule, a timeline team event is identified by its slug and compared with the member's team slugs.

## 2. Classify and pick

For each listed member, classify every candidate PR from the fetched data using the criteria above, in this order:

1. Determine for each request whether it is personal or via team(s), including the 5-second auto-assignment rule.
2. Ignore teams that already have another member personally requested (the ignore-a-team rule; not for auto-assigned requests). If every applicable team is ignored, the PR does not qualify.
3. Apply the "one team approval is enough" skip rule (for any applicable team, including auto-assigned ones).
4. Drop items that have not waited 24 hours yet.
5. Pick one of the remaining items:
   1. Any Group 1 item beats any Group 2 item.
   2. Within Group 1, take the most recent activity.
   3. Within Group 2, take the oldest relevant review request (the member's own or an applicable team's, whichever is earlier).

Label the pick with pr-queue's states naming the member: "Changes pushed, awaiting <handle>'s re-review", "Author replied to <handle>'s comments", "Changes requested on <handle>'s PR" (rule 1) / "Unanswered review comments on <handle>'s PR" (rule 2). Group 2 picks are labelled "Review requested" with the request date.

A team-only request skipped by the "one team approval is enough" rule does not qualify, so it is never picked, shown as "via <team>", or included in the team message. An item that is too recent also does not qualify: the pick is the best remaining item.

Members with no qualifying PR (including those whose only items are too recent) get no line in the list; they go in the final "Nothing waiting" line.

## 3. Print the list

Lead with `phaf-eng PR queue (N members, M PRs checked)`, where N is the number of listed members checked (normally 5) and M is the number of candidate PRs found for them. Then one line per member: Group 1 members first (most recent activity first), then Group 2 members (oldest request first). Each line has the member handle, `#number title (author)`, the state label, relative time, and the PR URL. Add "via <team slug>" when the only requests were team requests, including auto-assigned ones (several teams joined with ", ").

```
phaf-eng PR queue (5 members, 14 PRs checked)

Needs immediate attention
ArmanNVerily: #1234 Fix token refresh (K3vin-Weng), Changes pushed, awaiting ArmanNVerily's re-review, updated 2d ago, https://github.com/verily-src/verily1/pull/1234
S-GHub: #1198 Add retry to uploader (S-GHub), Changes requested on S-GHub's PR, updated 1d ago, https://github.com/verily-src/verily1/pull/1198

Not yet reviewed (oldest request first)
ypchang-verily: #1240 Rename config keys (rodolfo-verily), Review requested 2026-12-01, https://github.com/verily-src/verily1/pull/1240
K3vin-Weng: #1251 Add audit log (ArmanNVerily), Review requested 2026-12-02, via design-system-eng, https://github.com/verily-src/verily1/pull/1251

Nothing waiting: rodolfo-verily
```

State how many PRs were checked. If any lookup failed or was truncated (including any listed handle that is not on the team), say which one rather than hiding it. If no member has anything waiting, say so and stop.

## 4. Print the team message

After the list, print a `Team message` heading and a short plain-text message for the whole team channel (written for the team, not the user). The user pastes it themselves; never send it anywhere.

- **Items:** list every item in the list above (they have all already waited 24 hours or more), still showing how long each has waited.
- If the list is empty, print `Nothing to send today` instead of a message.
- Start with one short friendly line (e.g. a daily PR review nudge), then one line per person, then end with a line like `Reply in thread when you've picked one up.`
- Each person line: plain GitHub handle with no leading `@` (handles may not match Slack names, and a bare `@name` would notify the wrong person), the PR title and URL, how long it has waited (e.g. "waiting 3 days"), and what is needed: `re-review requested` (changes pushed or author replied), `review requested` (Group 2; add `via <team slug>` when only team requests apply), `reply needed on review comments` (own-PR rule 2) or `changes requested, waiting on author` (own-PR rule 1).
- Neutral, non-blaming wording. Longest-waiting first. No "Nothing waiting" line, and do not mention anyone with nothing to send.
- Short, plain text, no emojis, no markdown tables.

```
Team message

Daily PR review nudge:
- ypchang-verily: Rename config keys, https://github.com/verily-src/verily1/pull/1240, review requested, waiting 5 days
- K3vin-Weng: Add audit log, https://github.com/verily-src/verily1/pull/1251, review requested via design-system-eng, waiting 4 days
- S-GHub: Add retry to uploader, https://github.com/verily-src/verily1/pull/1198, changes requested, waiting on author, waiting 2 days
- ArmanNVerily: Fix token refresh, https://github.com/verily-src/verily1/pull/1234, re-review requested, waiting 1 day
Reply in thread when you've picked one up.
```

## 5. Offer next step

End by saying the user can run `/rp:pr-queue <handle>` for anyone's full queue (that skill handles picking, safe checkout, and review). Do not run it automatically.
