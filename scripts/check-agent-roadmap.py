#!/usr/bin/env python3
"""Offline roadmap behavior checks. No GitHub writes or local service changes."""

from datetime import datetime, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = spec_from_file_location("roadmap", Path(__file__).with_name("agent-roadmap.py"))
roadmap = module_from_spec(spec)
spec.loader.exec_module(roadmap)

NOW = datetime(2026, 12, 13, 11, 0, tzinfo=timezone.utc)
REPO = "example/demo"


def item(number=1, **fields):
    return dict({"number": number, "title": "Investigate refresh", "body": "",
                 "updatedAt": NOW.isoformat(), "closedByPullRequestsReferences": {"nodes": []},
                 "reviewDecision": None, "isDraft": False}, **fields)


def page(nodes, cursor=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": bool(cursor), "endCursor": cursor}}


def row(key="issues", **fields):
    return roadmap.classify(REPO, key, item(**fields), NOW)


class RoadmapTests(unittest.TestCase):
    def test_explicit_intent(self):
        self.assertEqual(row(title="Next sprint", body="An idea for next year")["lane"], "Later")
        self.assertEqual(row(body="Roadmap: Now")["lane"], "Now")
        planned = row(body="Notes\r\nRoadmap: Next\r\nRoadmap: Blocked\r\n")
        self.assertEqual(planned["lane"], "Next")
        self.assertTrue(planned["blocked"])
        self.assertEqual(row(labels={"nodes": [{"name": "roadmap:next"}]})["lane"], "Next")
        self.assertTrue(row("pulls", reviewDecision="CHANGES_REQUESTED")["blocked"])

    def test_activity_and_stale(self):
        old = (NOW - timedelta(days=14)).isoformat()
        self.assertTrue(row("pulls", updatedAt=old)["stale"])
        self.assertFalse(row(updatedAt=old)["stale"])
        linked = row(body="Roadmap: Next", updatedAt=old, closedByPullRequestsReferences={
            "nodes": [item(7, repository={"nameWithOwner": REPO})]})
        self.assertTrue(linked["conflict"])
        self.assertFalse(row(body="Roadmap: Now\nRoadmap: Blocked")["conflict"])
        self.assertTrue(row(body="Roadmap: Now\nRoadmap: Later")["conflict"])
        self.assertEqual((linked["lane"], linked["stale"], linked["detail"]),
                         ("Now", False, "Linked PR #7"))

    def test_finished_uses_outcome_and_actual_date(self):
        old = (NOW - timedelta(days=31)).isoformat()
        self.assertIsNone(row("completed", stateReason="NOT_PLANNED"))
        self.assertIsNone(row("merged", mergedAt=old))
        self.assertIsNone(row("completed", closedAt=old, stateReason="COMPLETED"))
        self.assertEqual(row("completed", closedAt="2026-12-11T23:45:00Z",
                             stateReason="COMPLETED")["updated"], "2026-12-12")
        self.assertEqual(row("merged", mergedAt=NOW.isoformat())["lane"], "Recently finished")

    def test_pagination(self):
        first = {"repository": {"issues": page([item()], "2"), "pulls": page([item(8)]),
                                "completed": page([]), "merged": page([])}}
        second = {"repository": {"issues": page([item(2)])}}
        with patch.object(roadmap, "request", side_effect=[first, second]) as call:
            rows = list(roadmap.records(REPO, True, NOW))
            self.assertEqual({r["number"] for r in rows}, {1, 2, 8})
            self.assertEqual(call.call_args.kwargs, {"owner": "example", "name": "demo", "issues": "2"})
        with patch.object(roadmap, "request", return_value={"repository": {
                "pulls": page([item()]), "merged": page([])}}):
            self.assertEqual([r["kind"] for r in roadmap.records(REPO, False, NOW)], ["PR"])

    def test_output_is_private_and_atomic(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(roadmap, "projects", return_value={REPO:True}):
            root = Path(temp)
            with patch.object(roadmap, "collect", return_value=[
                    row(title='A <script>bad()</script> & "quotes"', body="private detail")]):
                roadmap.refresh(root)
            output = root / "roadmap.html"
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            text = output.read_text()
            self.assertIn("&lt;script&gt;bad()", text)
            self.assertNotIn("private detail", text)
            with patch.object(roadmap, "collect", side_effect=RuntimeError("Offline")):
                with self.assertRaises(RuntimeError):
                    roadmap.refresh(root)
            self.assertEqual(output.read_text(), text)

    @unittest.skipUnless(shutil.which("chromium"), "Chromium unavailable")
    def test_board_controls(self):
        rows = [row("pulls", number=i) for i in range(1, 8)]
        rows += [row("pulls", number=10, updatedAt=(NOW - timedelta(days=15)).isoformat()),
                 row(number=11, body="Roadmap: Next\nRoadmap: Later\nRoadmap: Blocked", title="Investigate update")]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.html"
            probe = """<script>
            const visible = () => [...document.querySelectorAll('li')].filter(li => li.offsetWidth > 0).length;
            const form = document.querySelector('form');
            const [blocked, stale, conflict] = form.querySelectorAll('.attention button');
            const result = [visible()];
            document.querySelector('section button').click();
            result.push(visible());
            stale.click();
            result.push(visible(), document.querySelector('li:not([hidden]) a').href);
            blocked.click();
            result.push(visible(), document.querySelector('li:not([hidden]) a').href);
            conflict.click();
            result.push(visible(), document.querySelector('li:not([hidden]) a').href);
            form.querySelector('.reset').click();
            form.elements.query.value = 'no such record';
            form.dispatchEvent(new Event('input'));
            result.push(visible());
            document.body.dataset.probe = result.join(',');
            </script>"""
            path.write_text(roadmap.render(rows, "2026-12-13 12:00 CET", [REPO]) + probe)
            path.write_text(roadmap.build(path, "Fixture"))
            result = subprocess.run(["chromium", "--headless", "--no-first-run", "--disable-gpu",
                                     "--disable-background-networking", "--user-data-dir=" + temp + "/chrome",
                                     "--dump-dom", path.as_uri()], capture_output=True, timeout=30, check=True)
            self.assertIn(b'data-probe="6,8,1,https://github.com/example/demo/pull/10,1,https://github.com/example/demo/issues/11,1,https://github.com/example/demo/issues/11,0"', result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
