"""Check T3 quota mapping with synthetic GitHub responses, without signing in."""

from contextlib import ExitStack
from http.client import HTTPConnection
import json
import threading
import unittest
from unittest.mock import patch

import copilot_quota


class QuotaDocumentTests(unittest.TestCase):
    def test_fractional_credits_survive_integer_rounding(self):
        data = {
            "login": "private-login",
            "analytics_tracking_id": "private-tracking-id",
            "quota_reset_date_utc": "2030-01-01T00:00:00.000Z",
            "quota_snapshots": {
                "chat": {"unlimited": True, "entitlement": 0},
                "premium_interactions": {
                    "token_based_billing": True,
                    "entitlement": 200,
                    "quota_remaining": 199.8,
                    "remaining": 199,
                    "credits_used": 0,
                    "percent_remaining": 99.9,
                },
            },
        }
        document = copilot_quota.quota_document(data, "work_copilot")
        self.assertEqual(document["version"], 1)
        self.assertNotIn("private-", json.dumps(document))
        (account,) = document["accounts"]
        self.assertEqual(account["providerInstanceId"], "work_copilot")
        (window,) = account["windows"]
        self.assertEqual(window["id"], "premium_interactions")
        self.assertEqual(window["kind"], "monthly")
        self.assertIn("199.8", window["label"])
        self.assertIn("200", window["label"])
        self.assertAlmostEqual(window["usedPercent"], 0.1)
        self.assertEqual(window["resetsAt"], data["quota_reset_date_utc"])

    def test_free_plan_separates_chat_credits_from_completions_without_binding(self):
        snapshots = {
            "chat": {"token_based_billing": True, "entitlement": 200, "quota_remaining": 150},
            "completions": {"entitlement": 2000, "quota_remaining": 200},
            "premium_interactions": {"entitlement": 0, "quota_remaining": 0},
        }
        document = copilot_quota.quota_document({"quota_snapshots": snapshots})
        (account,) = document["accounts"]
        self.assertNotIn("providerInstanceId", account)
        windows = {window["id"]: window for window in account["windows"]}
        self.assertEqual(set(windows), {"chat", "completions"})
        self.assertIn("credit", windows["chat"]["label"].lower())
        self.assertEqual(windows["chat"]["usedPercent"], 25)
        self.assertEqual(windows["completions"]["usedPercent"], 90)

    def test_legacy_count_beats_rounded_percentage(self):
        snapshots = {
            "premium_interactions": {"entitlement": 300, "remaining": 299, "percent_remaining": 99.7},
        }
        document = copilot_quota.quota_document({"quota_snapshots": snapshots})
        (window,) = document["accounts"][0]["windows"]
        self.assertIn("299 of 300", window["label"])
        self.assertAlmostEqual(window["usedPercent"], 100 / 300, places=5)

    def test_legacy_requests_can_be_exhausted(self):
        snapshots = {
            "premium_interactions": {"entitlement": 300, "remaining": 0},
        }
        document = copilot_quota.quota_document({"quota_snapshots": snapshots})
        (window,) = document["accounts"][0]["windows"]
        self.assertIn("request", window["label"].lower())
        self.assertEqual(window["usedPercent"], 100)

    def test_no_readable_quota_does_not_report_a_full_allowance(self):
        for snapshots in (
            {},
            {"chat": {"unlimited": True, "entitlement": 200, "remaining": 200}},
            {"premium_interactions": {"entitlement": 0, "remaining": 0}},
        ):
            with self.subTest(snapshots=snapshots), self.assertRaises(ValueError):
                copilot_quota.quota_document({"quota_snapshots": snapshots})


class QuotaEndpointTests(unittest.TestCase):
    def test_authentication_cache_and_unavailable_response(self):
        with copilot_quota.QuotaServer(0, "test-key", None) as server, ExitStack() as stack:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            stack.callback(worker.join)
            stack.callback(server.shutdown)

            def get(token):
                client = HTTPConnection(*server.server_address, timeout=3)
                try:
                    client.request("GET", "/quota", headers={"Authorization": f"Bearer {token}"})
                    response = client.getresponse()
                    return response.status, response.read()
                finally:
                    client.close()

            with patch.object(copilot_quota, "fetch_quota", return_value=b"{}") as fetch:
                self.assertEqual(get("wrong")[0], 401)
                fetch.assert_not_called()
                self.assertEqual(get("test-key"), (200, b"{}"))
                self.assertEqual(get("test-key"), (200, b"{}"))
                fetch.assert_called_once_with(None)

                server.expires = 0
                fetch.side_effect = ValueError("private failure detail")
                status, body = get("test-key")
                self.assertEqual(status, 503)
                self.assertNotIn(b"private", body)


if __name__ == "__main__":
    unittest.main()
