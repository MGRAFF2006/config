#!/usr/bin/env python3
"""Expose the signed-in GitHub CLI account's Copilot allowance to T3 Code."""

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import math
from pathlib import Path
import secrets
import subprocess
import time


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def quota_document(data: dict, provider_id: str | None = None) -> dict:
    snapshots = data.get("quota_snapshots")
    if not isinstance(snapshots, dict):
        raise ValueError("Missing Copilot quotas")
    reset = data.get("quota_reset_date_utc") or data.get("quota_reset_date")
    resets_at = None
    if isinstance(reset, str):
        try:
            date = datetime.fromisoformat(reset.replace("Z", "+00:00"))
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            resets_at = date.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        except ValueError:
            pass

    windows = []
    for key, name in (("premium_interactions", "Premium requests"),
                      ("chat", "Chat"), ("completions", "Completions")):
        quota = snapshots.get(key)
        if not isinstance(quota, dict) or quota.get("unlimited"):
            continue
        limit = quota.get("entitlement")
        if not number(limit) or limit <= 0:
            continue
        credits = key != "completions" and quota.get("token_based_billing")
        if credits:
            name = "AI credits"
        # Whole request counts are exact, but integer credits can truncate a fraction.
        left = quota.get("quota_remaining")
        percent = quota.get("percent_remaining")
        if not number(left) and (not credits or not number(percent)):
            left = quota.get("remaining")
        if number(left):
            left = max(0, min(left, limit))
            percent = 100 * left / limit
            count = f"{left:,.2f}".rstrip("0").rstrip(".")
            label = f"{name} · {count} of {limit:,} left"
        elif number(percent) and 0 <= percent <= 100:
            label = f"{name} · {limit:,} included"
        else:
            continue
        window = {
            "id": key,
            "kind": "monthly",
            "label": label,
            "usedPercent": round(100 - percent, 6),
        }
        if resets_at:
            window["resetsAt"] = resets_at
        windows.append(window)
    if not windows:
        raise ValueError("No metered Copilot allowance")
    account = {"id": "copilot", "label": "Monthly allowance", "windows": windows}
    if provider_id:
        account["providerInstanceId"] = provider_id
    return {"version": 1, "accounts": [account]}


def fetch_quota(provider_id):
    response = subprocess.run(
        ["gh", "api", "--hostname", "github.com", "/copilot_internal/user"],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL, timeout=6,
    )
    data = json.loads(response.stdout)
    if not isinstance(data, dict):
        raise ValueError("Invalid response")
    return json.dumps(quota_document(data, provider_id), ensure_ascii=False).encode()


class QuotaHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log requests, including malformed ones.

    def do_GET(self):
        if self.path != "/quota":
            self.send_error(404)
            return
        auth = self.headers.get("Authorization", "").encode()
        if not secrets.compare_digest(auth, self.server.authorization):
            self.send_error(401)
            return
        try:
            body = self.server.quota()
        except (ValueError, OSError, subprocess.SubprocessError):
            self.send_error(503, "Copilot quota unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


class QuotaServer(HTTPServer):
    def __init__(self, port, token, provider_id):
        self.authorization = b"Bearer " + token.encode("ascii")
        self.provider_id = provider_id
        self.expires = 0
        super().__init__(("127.0.0.1", port), QuotaHandler)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(8)
        return connection, address

    def quota(self):
        if time.monotonic() >= self.expires:
            self.body = fetch_quota(self.provider_id)
            self.expires = time.monotonic() + 30
        return self.body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=52731)
    parser.add_argument("--provider-id", help="Optional T3 Copilot provider instance ID")
    args = parser.parse_args()
    path = Path.home() / ".config/t3-copilot-quota/token"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.exists():
        path.touch(mode=0o600, exist_ok=False)
        path.write_text(secrets.token_urlsafe(32), encoding="ascii")
    token = path.read_text(encoding="ascii").strip()
    if not token:
        raise SystemExit("Empty local token file")
    with QuotaServer(args.port, token, args.provider_id) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
