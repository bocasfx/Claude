---
name: team-pr-queue
description: Lists open pull requests in verily-src/verily1 that need attention from ArmanNVerily, ypchang-verily, K3vin-Weng, rodolfo-verily or S-GHub and have had no activity in the last 24 hours. Takes no arguments. Use when the user asks what the team is waiting on, who needs a review, or invokes /team-pr-queue.
---

# Team PR queue

List every open PR in `verily-src/verily1` that needs attention from one of the members below and has had no activity for 24 hours or more.

## Members

ArmanNVerily (@Arman Naeimian), ypchang-verily (@Anson Chang), K3vin-Weng (@Kevin Weng), rodolfo-verily (@Rodolfo Palacios), S-GHub (@Sanchit Gogia)

The list is fixed; edit it here to add or remove people. Nobody else may appear in the output.

Each member's name must be followed by their Slack handle in parentheses.

Everything is read-only. Never comment, approve, check out branches, or post anywhere.

## What counts as "needs attention"

For each member, a PR qualifies when it is open, not a draft, and either:

- **Review requested from them:** the member is personally listed as a requested reviewer (GitHub keeps the request until they review, and a re-request adds it back). Team-only requests are not counted.
- **Changes requested on their own PR:** the member is the author and the PR's review decision is changes requested.

"No activity for 24 hours" means the PR's `updatedAt` is more than 24 hours ago (commits, comments, reviews and review requests all update it).

## Steps

1. If `gh auth status` fails, stop and tell the user to run `gh auth login`.
2. Compute the cutoff: 24 hours ago in UTC, formatted `YYYY-MM-DDTHH:MM:SSZ` (`date -u -v-24H +%Y-%m-%dT%H:%M:%SZ` on macOS).
3. Find candidates. For each member, run two searches (handles are fixed and match `[A-Za-z0-9-]+`; never put any other string in a command). Pause about 3 seconds between every GitHub call to stay under the secondary rate limit:

   ```
   gh search prs --repo verily-src/verily1 --state open --draft=false --review-requested <m> --updated "<<cutoff>" --limit 100 --json number,title,url,author,updatedAt
   gh search prs --repo verily-src/verily1 --state open --draft=false --author <m> --review changes_requested --updated "<<cutoff>" --limit 100 --json number,title,url,author,updatedAt
   ```

   Note: `--review-requested <m>` also matches PRs where a team `<m>` belongs to was requested, so its results are only candidates. Step 4 confirms personal requests. Own-PR results need no confirmation.
4. Confirm personal requests. For each distinct PR number from the `--review-requested` searches (once per PR, not per member), get its current reviewers:

   ```
   gh pr view <number> --repo verily-src/verily1 --json reviewRequests --jq '[.reviewRequests[] | if .login then .login else "team:" + .slug end] | join(",")' 2>/dev/null
   ```

   Entries without a `team:` prefix are personal requests. A member's review-requested match counts only if their handle is in that list. Cache the result per PR; step 5 reuses it.
5. **Unassigned team requests.** Find PRs where the `phaf-eng` team was asked to review but nobody on the team was asked personally:
   1. Get the full team roster (all members, not just the five above): `gh api orgs/verily-src/teams/phaf-eng/members --paginate --jq '.[].login'`. If it fails, skip this section and say so.
   2. Search with a raw qualifier after `--` (`gh search prs` has no team-review flag, and quoting the whole query in one string fails): `gh search prs --repo verily-src/verily1 --state open --draft=false --updated "<<cutoff>" --limit 100 --json number,title,url,author,updatedAt -- "team-review-requested:verily-src/phaf-eng"`.
   3. Get each result's requests with the step 4 command (reuse the cache).
   4. Keep the PR only if no personal login is on the roster and `team:verily-src/phaf-eng` is in the list.

Failure handling: if a search returns exactly 100 results, say it may be truncated. On a rate-limit error, stop and tell the user which part is missing. If any call fails, say which one. A PR can match more than one member or reason; show it once per member and reason.

## Output

Print the whole list as raw markdown source inside one fenced code block, so the user can copy the text exactly and paste it into Slack, which interprets the markdown (bold names, linked PR numbers) when its "Format messages with markdown" setting is on. Inside the block, use only the syntax shown below. No tables, no emojis, no `#` headings (Slack mangles them on paste), and no bold except the member names and the phaf-eng heading. No leading `@` on handles (a bare `@name` could notify the wrong person).

Every PR is one line in exactly this format:

```
* [<pr-number>](<pr_url>) - <message> - <time_since>
```

- `[<pr-number>](<pr_url>)`: a markdown link whose text is `#` followed by the number (e.g. `#1234`) and whose target is the full PR URL. Do not repeat the URL elsewhere on the line.
- `<message>`: the PR title followed by the reason in parentheses: `(review requested)` or `(changes requested on own PR)`, e.g. `Fix token refresh (review requested)`. If the title contains markdown characters (backticks, `[`, `]`, `*`, `_`), leave them as they are.
- `<time_since>`: time since last activity, in whole days (`4d`), or hours (`26h`) when under 2 days.

Group by member, with a bold line `**<member_github_handle>**` (e.g. `**ArmanNVerily**`) above that member's PRs, oldest activity first. Do not print a "Nothing waiting" line or mention members with no PRs. Then the phaf-eng section (omit it if empty), headed `**phaf-eng**` in the same style as the member names. It lists PRs requested from the team with no individual assigned.

```
phaf-eng PR queue (no activity in 24h+)

**ArmanNVerily**
* [#1234](https://github.com/verily-src/verily1/pull/1234) - Fix token refresh (review requested) - 3d

**S-GHub**
* [#1198](https://github.com/verily-src/verily1/pull/1198) - Add retry to uploader (changes requested on own PR) - 2d

**phaf-eng**
* [#1260](https://github.com/verily-src/verily1/pull/1260) - Update CI image (review requested) - 2d
```

Notes about failed or possibly truncated searches go after the code block, outside it, so the copied text stays clean. Tell the user the markdown rendering in Slack depends on its "Format messages with markdown" setting, and that this is untested.

If nothing qualifies for anyone, say so. Mention any failed or possibly truncated search.

End by noting that `/rp:pr-queue <handle>` shows someone's full queue. Do not run it automatically.
