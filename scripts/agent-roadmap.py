#!/usr/bin/env python3
"""Refresh the private roadmap from GitHub without writing to GitHub."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

from roadmap_view import render

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'agent/skills/html/scripts'))
from build_report import build

BERLIN = ZoneInfo("Europe/Berlin")
RECENT = timedelta(days=30)
STALE = timedelta(days=14)
DIRECTORY = Path.home() / ".local/state/agent-roadmap"

REPOSITORIES = """
query($cursor: String) {
  viewer {
    login
    repositories(first:100, after:$cursor, ownerAffiliations:OWNER, isFork:false,
                 isArchived:false, orderBy:{field:NAME, direction:ASC}) {
      nodes { nameWithOwner hasIssuesEnabled }
      pageInfo { hasNextPage endCursor }
    }
  }
}"""


def request(query, **variables):
    # Keep response bodies and GitHub error diagnostics out of service logs.
    result = subprocess.run(
        ["gh", "api", "--hostname", "github.com", "graphql", "--input", "-"],
        input=json.dumps({"query": query, "variables": variables}),
        capture_output=True, text=True, timeout=45,
    )
    if result.returncode:
        raise RuntimeError("GitHub read failed. Check gh authentication, network and quota.")
    response = json.loads(result.stdout)
    if response.get("errors") or not response.get("data"):
        raise RuntimeError("GitHub returned an incomplete result.")
    return response["data"]


def advance(page, previous):
    if not page["hasNextPage"]:
        return None
    cursor = page["endCursor"]
    if not cursor or cursor == previous:
        raise RuntimeError("GitHub pagination stopped advancing.")
    return cursor


def projects():
    cursor = None
    repos = {}
    while True:
        viewer = request(REPOSITORIES, cursor=cursor)["viewer"]
        page = viewer["repositories"]
        for repo in page["nodes"]:
            name = repo["nameWithOwner"]
            if name.split("/")[0].casefold() != viewer["login"].casefold():
                raise RuntimeError("Unexpected repository owner.")
            repos[name] = repo["hasIssuesEnabled"]
        cursor = advance(page["pageInfo"], cursor)
        if not cursor:
            if not repos:
                raise RuntimeError("No owned repositories returned.")
            return repos


# Each connection has its own cursor. Fetch only unfinished connections again.
LABELS = "labels(first:100) { nodes { name } }"
FIELDS = {
    "issues": ("issues", "OPEN", LABELS + """
        body closedByPullRequestsReferences(first:10, includeClosedPrs:false) {
            nodes { number updatedAt repository { nameWithOwner } }
        }"""),
    "pulls": ("pullRequests", "OPEN", LABELS + " isDraft reviewDecision"),
    "completed": ("issues", "CLOSED", "closedAt stateReason"),
    "merged": ("pullRequests", "MERGED", "mergedAt"),
}


def records(repo, has_issues, now):
    owner, name = repo.split("/")
    cursors = {k: None for k, (field, _, _) in FIELDS.items() if has_issues or field != "issues"}
    while cursors:
        parts = []
        params = ", ".join(f"${k}:String" for k in cursors)
        for key in cursors:
            field, state, extra = FIELDS[key]
            parts.append(f"""
              {key}:{field}(first:100, after:${key}, states:{state},
                             orderBy:{{field:UPDATED_AT,direction:DESC}}) {{
                nodes {{ number title updatedAt {extra} }}
                pageInfo {{ hasNextPage endCursor }}
              }}""")
        query = f"""query($owner:String!, $name:String!, {params}) {{
          repository(owner:$owner, name:$name) {{ {''.join(parts)} }}
        }}"""
        data = request(query, owner=owner, name=name, **cursors)["repository"]
        if not data:
            raise RuntimeError("Repository became unavailable during refresh.")
        following = {}
        for key, cursor in cursors.items():
            items = data[key]
            for item in items["nodes"]:
                # An older update bounds both closedAt and mergedAt.
                if key in ("completed", "merged") and instant(item["updatedAt"]) < now - RECENT:
                    break
                row = classify(repo, key, item, now)
                if row:
                    yield row
            else:
                nxt = advance(items["pageInfo"], cursor)
                if nxt:
                    following[key] = nxt
        cursors = following


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def classify(repo, key, item, now):
    conflict = False
    pr = key in ("pulls", "merged")
    date = instant(item["updatedAt"])
    labels = {l["name"].casefold() for l in item.get("labels", {}).get("nodes", [])}
    blocked = bool(labels & {"blocked", "roadmap:blocked", "status: blocked"})
    if key in ("completed", "merged"):
        if not pr and item["stateReason"] != "COMPLETED":
            return None
        date = instant(item["mergedAt" if pr else "closedAt"])
        if date < now - RECENT:
            return None
        lane, detail = "Recently finished", "Merged" if pr else "Completed"
    elif pr:
        changes = item["reviewDecision"] == "CHANGES_REQUESTED"
        blocked |= changes
        lane, detail = "Now", "Changes requested" if changes else "Open PR"
    else:
        # A standalone issue line also works where the project uses no labels.
        markers = set(re.findall(r"(?im)^Roadmap:[ \t]*(now|next|later|blocked)[ \t]*\r?$",
                                 item["body"].casefold()))
        markers.update(label.removeprefix("roadmap:").strip() for label in labels
                       if label.startswith("roadmap:"))
        blocked |= "blocked" in markers
        if "in progress" in labels:
            markers.add("now")
        if "next" in labels:
            markers.add("next")
        links = item["closedByPullRequestsReferences"]["nodes"]
        if links:
            markers.add("now")
        conflict = len(markers & {"next", "now", "later"}) > 1
        if links:
            link = max(links, key=lambda x: instant(x["updatedAt"]))
            target = link["repository"]["nameWithOwner"]
            prefix = "" if repo == target else target
            lane, detail = "Now", f"Linked PR {prefix}#{link['number']}"
            date = max(date, instant(link["updatedAt"]))
        elif "now" in markers:
            lane, detail = "Now", "In progress"
        elif "next" in markers:
            lane, detail = "Next", "Planned"
        else:
            lane, detail = "Later", "Unscheduled"
    return dict(repo=repo, number=item["number"], title=item["title"],
                url=f"https://github.com/{repo}/{'pull' if pr else 'issues'}/{item['number']}",
                lane=lane, detail=detail, kind="PR" if pr else "Issue",
                updated=date.astimezone(BERLIN).date().isoformat(),
                stale=lane in ("Now", "Next") and now - date >= STALE,
                draft=item.get("isDraft", False), blocked=blocked, conflict=conflict, timestamp=date)


def collect(repos, now):
    def read(repo):
        return list(records(repo, repos[repo], now))

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = {r["url"]: r for batch in pool.map(read, repos) for r in batch}
    return sorted(rows.values(), key=lambda r: r["timestamp"], reverse=True)


def refresh(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.is_symlink() or directory.stat().st_mode & 0o077:
        raise RuntimeError("Use a private roadmap directory (mode 0700).")
    with (directory / "refresh.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        now = datetime.now(timezone.utc)
        repos = projects()
        rows = collect(repos, now)
        generated = now.astimezone(BERLIN).strftime("%Y-%m-%d %H:%M %Z")
        with tempfile.TemporaryDirectory(dir=directory) as work:
            body = Path(work) / "body.html"
            body.write_text(render(rows, generated, list(repos)), encoding="utf-8")
            report = Path(work) / "roadmap.html"
            report.write_text(build(body, "Project roadmap"), encoding="utf-8")
            report.chmod(0o600)
            report.replace(directory / "roadmap.html")
        counts = Counter(r["lane"] for r in rows if not r["stale"])
        print(f"{generated} · {len(repos)} repositories · {len(rows)} records · {dict(counts)}")
        print(f"Blocked: {sum(r['blocked'] for r in rows)} · Stale: {sum(r['stale'] for r in rows)}"
              f" · Conflicting status: {sum(r['conflict'] for r in rows)}")
        print(directory / "roadmap.html")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        refresh(DIRECTORY)
    except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError) as exc:
        sys.exit(f"Roadmap refresh failed ({exc}). Previous snapshot preserved.")
