#!/usr/bin/env python3
"""Compare PR review response times between two date windows (read-only).

Only reads from GitHub through `gh api graphql`. Durations are business hours
(Mon-Fri in --tz, minus optional holidays).
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import date, datetime, time as dtime, timedelta, timezone
from zoneinfo import ZoneInfo

MEMBERS = {"ArmanNVerily", "ypchang-verily", "K3vin-Weng", "rodolfo-verily", "S-GHub"}
TEAM_SLUG = "verily-src/phaf-eng"
PAUSE_SECONDS = 3
SEARCH_CAP = 1000
PAGE_SIZE = 25

TIMELINE_FIELDS = """
  pageInfo { hasNextPage endCursor }
  nodes {
    __typename
    ... on ReviewRequestedEvent {
      createdAt
      requestedReviewer {
        __typename
        ... on User { login }
        ... on Team { combinedSlug }
      }
    }
    ... on ReviewRequestRemovedEvent { createdAt }
    ... on ReadyForReviewEvent { createdAt }
    ... on PullRequestReview { submittedAt state author { __typename login } }
    ... on PullRequestCommit { commit { committedDate } }
  }
"""
ITEM_TYPES = (
    "[REVIEW_REQUESTED_EVENT, READY_FOR_REVIEW_EVENT, PULL_REQUEST_REVIEW, "
    "PULL_REQUEST_COMMIT, REVIEW_REQUEST_REMOVED_EVENT]"
)

SEARCH_QUERY = (
    """
query($q: String!, $first: Int!, $after: String) {
  search(query: $q, type: ISSUE, first: $first, after: $after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes {
      ... on PullRequest {
        id number url createdAt mergedAt state isDraft
        author { __typename login }
        timelineItems(first: 100, itemTypes: %s) {%s}
      }
    }
  }
}
"""
    % (ITEM_TYPES, TIMELINE_FIELDS)
)

TIMELINE_QUERY = (
    """
query($id: ID!, $after: String) {
  node(id: $id) {
    ... on PullRequest {
      timelineItems(first: 100, after: $after, itemTypes: %s) {%s}
    }
  }
}
"""
    % (ITEM_TYPES, TIMELINE_FIELDS)
)


class GhError(Exception):
    pass


# ---------- pure helpers ----------


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def parse_window(text):
    try:
        lo, hi = text.split(":")
        lo_d, hi_d = date.fromisoformat(lo), date.fromisoformat(hi)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"bad window {text!r}, want YYYY-MM-DD:YYYY-MM-DD") from exc
    if lo_d > hi_d:
        raise argparse.ArgumentTypeError(f"window {text!r} starts after it ends")
    return lo_d, hi_d


def load_holidays(path):
    if not path:
        return set()
    days = set()
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.split("#", 1)[0].strip()
            if line:
                days.add(date.fromisoformat(line))
    return days


def business_hours(start, end, tz, holidays=frozenset()):
    """Hours between two aware datetimes, counting only Mon-Fri non-holiday local days."""
    if end <= start:
        return 0.0
    start_local, end_local = start.astimezone(tz), end.astimezone(tz)
    total = 0.0
    day = start_local.date()
    while day <= end_local.date():
        if day.weekday() < 5 and day not in holidays:
            day_start = datetime.combine(day, dtime.min, tzinfo=tz).astimezone(timezone.utc)
            day_end = datetime.combine(day + timedelta(days=1), dtime.min, tzinfo=tz).astimezone(
                timezone.utc
            )
            lo = max(start.astimezone(timezone.utc), day_start)
            hi = min(end.astimezone(timezone.utc), day_end)
            if hi > lo:
                total += (hi - lo).total_seconds() / 3600
        day += timedelta(days=1)
    return total


def percentile(values, pct):
    """Linear-interpolation percentile (pct in 0..100); None for empty input."""
    if not values:
        return None
    ordered = sorted(values)
    pos = (len(ordered) - 1) * pct / 100
    lo = int(pos)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def summarize(values):
    return {"n": len(values), "median": percentile(values, 50), "p90": percentile(values, 90)}


# ---------- gh access ----------


class Gh:
    def __init__(self, pause=PAUSE_SECONDS, sleep=time.sleep):
        self.pause, self.sleep, self.calls = pause, sleep, 0

    def graphql(self, query, **variables):
        if self.calls:
            self.sleep(self.pause)
        self.calls += 1
        cmd = ["gh", "api", "graphql", "-f", f"query={query}"]
        for key, val in variables.items():
            if val is None:
                continue
            cmd += ["-F" if isinstance(val, int) else "-f", f"{key}={val}"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise GhError(proc.stderr.strip() or proc.stdout.strip())
        data = json.loads(proc.stdout)
        if data.get("errors"):
            raise GhError(json.dumps(data["errors"]))
        return data["data"]


def check_auth():
    return subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0


def fetch_range(gh, repo, lo, hi, warnings):
    """All non-draft PRs created lo..hi (UTC dates); splits ranges over the 1000 cap."""
    query = f"repo:{repo} is:pr draft:false created:{lo}..{hi}"
    results, after = [], None
    while True:
        data = gh.graphql(SEARCH_QUERY, q=query, first=PAGE_SIZE, after=after)["search"]
        if after is None and data["issueCount"] > SEARCH_CAP:
            if lo < hi:
                mid = lo + (hi - lo) // 2
                return fetch_range(gh, repo, lo, mid, warnings) + fetch_range(
                    gh, repo, mid + timedelta(days=1), hi, warnings
                )
            warnings.append(
                f"TRUNCATED: {data['issueCount']} PRs created on {lo} but GitHub returns at most "
                f"{SEARCH_CAP}; results for that day are incomplete."
            )
        results += [n for n in data["nodes"] if n]
        if not data["pageInfo"]["hasNextPage"]:
            return results
        after = data["pageInfo"]["endCursor"]


def full_timeline(gh, node):
    items = node["timelineItems"]
    nodes = list(items["nodes"])
    while items["pageInfo"]["hasNextPage"]:
        items = gh.graphql(
            TIMELINE_QUERY, id=node["id"], after=items["pageInfo"]["endCursor"]
        )["node"]["timelineItems"]
        nodes += items["nodes"]
    return nodes


# ---------- PR model and metrics ----------


def is_bot(actor):
    return bool(actor) and (actor.get("__typename") == "Bot" or actor["login"].endswith("[bot]"))


def build_pr(node, timeline):
    """Normalize a GraphQL PR node plus its full timeline into plain datetimes."""
    pr = {
        "number": node["number"],
        "state": node["state"],
        "author": (node["author"] or {}).get("login"),
        "author_is_bot": is_bot(node["author"]),
        "created": parse_ts(node["createdAt"]),
        "merged": parse_ts(node["mergedAt"]) if node["mergedAt"] else None,
        "requests": [],
        "ready": [],
        "reviews": [],
        "commits": [],
    }
    for item in timeline:
        kind = item["__typename"]
        if kind == "ReviewRequestedEvent":
            who = item["requestedReviewer"] or {}
            login = who.get("login") if who.get("__typename") == "User" else None
            team = who.get("combinedSlug") if who.get("__typename") == "Team" else None
            pr["requests"].append((parse_ts(item["createdAt"]), login, team))
        elif kind == "ReadyForReviewEvent":
            pr["ready"].append(parse_ts(item["createdAt"]))
        elif kind == "PullRequestReview" and item["submittedAt"] and item["state"] != "PENDING":
            actor = item["author"]
            if actor and not is_bot(actor):
                pr["reviews"].append((parse_ts(item["submittedAt"]), actor["login"], item["state"]))
        elif kind == "PullRequestCommit":
            pr["commits"].append(parse_ts(item["commit"]["committedDate"]))
    pr["reviews"].sort()
    pr["commits"].sort()
    return pr


def qualifying_requests(pr):
    return sorted(t for t, login, team in pr["requests"] if login in MEMBERS or team == TEAM_SLUG)


def in_cohort(pr):
    return not pr["author_is_bot"] and bool(qualifying_requests(pr))


def ready_time(pr):
    return min(pr["ready"]) if pr["ready"] else None


def later(*times):
    present = [t for t in times if t is not None]
    return max(present)


def first_review_hours(pr, tz, holidays):
    """Returns ('ok', hours) or ('waiting', None)."""
    start = later(qualifying_requests(pr)[0], ready_time(pr))
    for when, login, _ in pr["reviews"]:
        if login != pr["author"] and when >= start:
            return "ok", business_hours(start, when, tz, holidays)
    return "waiting", None


def rereview_cycles(pr, tz, holidays):
    """Returns (hours list, still-waiting count, skipped count) for CHANGES_REQUESTED cycles."""
    hours, waiting, skipped = [], 0, 0
    others = [r for r in pr["reviews"] if r[1] != pr["author"]]
    for idx, (cr_time, cr_login, state) in enumerate(others):
        if state != "CHANGES_REQUESTED":
            continue
        following = others[idx + 1 :]
        if not following:
            waiting += 1
            continue
        next_time = following[0][0]
        commits = [c for c in pr["commits"] if cr_time < c < next_time]
        rerequests = [
            t for t, login, _ in pr["requests"] if login == cr_login and cr_time < t < next_time
        ]
        marks = commits[-1:] + rerequests[-1:]
        if not marks:
            skipped += 1
            continue
        hours.append(business_hours(max(marks), next_time, tz, holidays))
    return hours, waiting, skipped


def merge_hours(pr, tz, holidays):
    start = later(pr["created"], ready_time(pr))
    return business_hours(start, pr["merged"], tz, holidays)


def compute_window(prs, tz, holidays):
    first, rereview, merge = [], [], []
    first_waiting_open = first_other = 0
    re_waiting = re_skipped = 0
    merge_open = merge_closed = 0
    for pr in prs:
        status, hrs = first_review_hours(pr, tz, holidays)
        if status == "ok":
            first.append(hrs)
        elif pr["state"] == "OPEN":
            first_waiting_open += 1
        else:
            first_other += 1
        hrs_list, waiting, skipped = rereview_cycles(pr, tz, holidays)
        rereview += hrs_list
        if pr["state"] == "OPEN":
            re_waiting += waiting
        re_skipped += skipped
        if pr["merged"]:
            merge.append(merge_hours(pr, tz, holidays))
        elif pr["state"] == "OPEN":
            merge_open += 1
        else:
            merge_closed += 1
    return {
        "cohort": len(prs),
        "first_review": {
            **summarize(first),
            "still_waiting_open": first_waiting_open,
            "closed_without_review": first_other,
        },
        "re_review": {
            **summarize(rereview),
            "still_waiting_open": re_waiting,
            "cycles_without_commit_or_rerequest": re_skipped,
        },
        "merge": {
            **summarize(merge),
            "still_open": merge_open,
            "closed_unmerged": merge_closed,
        },
    }


def median_change(before, after):
    if before["median"] is None or after["median"] is None:
        return None
    delta = after["median"] - before["median"]
    pct = delta / before["median"] * 100 if before["median"] else None
    return {"hours": delta, "percent": pct}


# ---------- orchestration ----------


def collect(gh, repo, window, tz, warnings):
    lo, hi = window
    raw = fetch_range(gh, repo, lo - timedelta(days=1), hi + timedelta(days=1), warnings)
    seen, prs = set(), []
    for node in raw:
        if node["number"] in seen or node["isDraft"]:
            continue
        seen.add(node["number"])
        created_day = parse_ts(node["createdAt"]).astimezone(tz).date()
        if not lo <= created_day <= hi:
            continue
        if is_bot(node["author"]):
            continue
        # Cheap pre-filter on the first page of events avoids paging timelines of non-cohort PRs.
        first_page = build_pr(node, node["timelineItems"]["nodes"])
        if not node["timelineItems"]["pageInfo"]["hasNextPage"] and not in_cohort(first_page):
            continue
        pr = build_pr(node, full_timeline(gh, node))
        if in_cohort(pr):
            prs.append(pr)
    return prs


METRICS = [
    ("first_review", "Time to first review", "still_waiting_open", "closed_without_review"),
    ("re_review", "Time to re-review", "still_waiting_open", "cycles_without_commit_or_rerequest"),
    ("merge", "Time to merge", "still_open", "closed_unmerged"),
]


def fmt(value):
    return "-" if value is None else f"{value:.1f}"


def render(report):
    lines = [
        f"PR review metrics for {report['repo']} (business hours, Mon-Fri, tz {report['tz']})",
        f"Before: {report['windows']['before']}  cohort={report['before']['cohort']}",
        f"After:  {report['windows']['after']}  cohort={report['after']['cohort']}",
    ]
    for key, title, wait_key, other_key in METRICS:
        lines += ["", title]
        rows = [["window", "n", "median_h", "p90_h", wait_key, other_key]]
        for name in ("before", "after"):
            m = report[name][key]
            rows.append([name, str(m["n"]), fmt(m["median"]), fmt(m["p90"]), str(m[wait_key]), str(m[other_key])])
        widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
        for row in rows:
            lines.append("  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip())
        change = report["median_change"][key]
        if change is None:
            lines.append("Change in median: n/a (a window has no data)")
        else:
            pct = "n/a" if change["percent"] is None else f"{change['percent']:+.0f}%"
            lines.append(f"Change in median: {change['hours']:+.1f} h ({pct})")
    lines += [
        "",
        "Note: a before/after comparison does not prove cause. Other changes in the same",
        "period (team size, PR size, holidays, release pressure) can move these numbers.",
    ]
    return "\n".join(lines)


def build_report(args, gh, tz, holidays):
    warnings = []
    windows = {"before": args.before, "after": args.after}
    result = {
        name: compute_window(collect(gh, args.repo, win, tz, warnings), tz, holidays)
        for name, win in windows.items()
    }
    return {
        "repo": args.repo,
        "tz": args.tz,
        "windows": {k: f"{v[0]}..{v[1]}" for k, v in windows.items()},
        **result,
        "median_change": {
            key: median_change(result["before"][key], result["after"][key])
            for key, *_ in METRICS
        },
        "warnings": warnings,
        "note": "A before/after comparison does not prove cause.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=parse_window)
    parser.add_argument("--after", required=True, type=parse_window)
    parser.add_argument("--repo", default="verily-src/verily1")
    parser.add_argument("--tz", default="UTC")
    parser.add_argument("--holidays")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        tz = ZoneInfo(args.tz)
        holidays = load_holidays(args.holidays)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    if not check_auth():
        print("gh is not authenticated. Run `gh auth login` and retry.", file=sys.stderr)
        return 2
    try:
        report = build_report(args, Gh(), tz, holidays)
    except GhError as exc:
        print(f"gh call failed (results incomplete, nothing printed): {exc}", file=sys.stderr)
        return 1
    for warning in report["warnings"]:
        print(f"WARNING: {warning}", file=sys.stderr)
    print(json.dumps(report, indent=2) if args.json else render(report))
    if report["warnings"] and not args.json:
        print("\n" + "\n".join(f"WARNING: {w}" for w in report["warnings"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
