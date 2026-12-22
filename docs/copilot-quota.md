# GitHub Copilot credits in T3 Code

[This standalone adapter](../scripts/copilot_quota.py) adds the monthly allowance
to **Usage → Limits** using [T3's HTTP quota source](https://github.com/pingdotgg/t3code/blob/main/docs/user/usage.md#connect-an-http-quota-source).
It leaves your T3 installation and Copilot provider unchanged. It shows the
account balance across Copilot clients. It cannot attribute cost to threads
or populate historical Cost and Tokens charts.

## Try it

Run the adapter on the machine hosting the T3 server. You need Python 3.10+
and GitHub CLI (`gh`) signed in to github.com with Copilot access. Check that
`gh api user --jq .login` matches your Copilot account. The adapter follows
the GitHub CLI account, including any token overrides in its environment.

Download [copilot_quota.py](../scripts/copilot_quota.py) and run it in a terminal.

```sh
python3 copilot_quota.py
```

1. In a second terminal, read the local bearer token from
   `~/.config/t3-copilot-quota/token`. The first run generates it. Keep it private.
2. On that environment, open **Settings → Providers → Usage providers → Add HTTP source**.
   Enter `http://127.0.0.1:52731/quota`, the local bearer token and the label
   **GitHub Copilot**. Never put a GitHub access token in this field.
3. Refresh **Usage → Limits**. Look for **GitHub Copilot** and the remaining
   balance under **Monthly allowance**. A successful response is cached for 30 seconds.

Use `--port` to change the loopback port and adjust the URL accordingly.
To also bind the quota to thread details, pass `--provider-id` with the exact
T3 instance ID. Omit it if you only need the Limits page.

## Start at login on Linux

The [user service](../systemd/user/t3-copilot-quota.service) assumes this repo
lives at `~/Documents/config` and the provider ID is `github_copilot`.
Adjust its command for your paths and ID, or omit the ID. Stop the foreground
copy first. Run this from the repository root.

```sh
systemctl --user enable --now "$PWD/systemd/user/t3-copilot-quota.service"
systemctl --user status t3-copilot-quota.service
```

## Details and troubleshooting

The adapter calls `gh api --hostname github.com /copilot_internal/user`.
This is an internal GitHub endpoint and its fields can change. If T3 reports
an unavailable source, check the service and run the following in the same
environment. The first command checks access without printing account data.
The second runs the offline tests from the repository root.

```sh
gh api --hostname github.com /copilot_internal/user --silent
python3 scripts/test_copilot_quota.py
```

The adapter uses fractional `quota_remaining` when available. It skips
unlimited and zero-entitlement buckets. On a failed read or when no metered
allowance is available, it returns HTTP 503. It sends T3 the allowance,
percentage used and reset time when available, and no GitHub credentials or
login. Anyone with access to Usage in that T3 environment may see the balance.

To remove it, delete the HTTP source in T3, stop the foreground process or run
`systemctl --user disable --now t3-copilot-quota.service`, then remove the
local token file if you no longer use it.

## Optional desktop preview

The laptop launcher can run a private desktop build from
`~/.local/share/t3code/nightly-local` while its `t3code.desktop` version
matches the installed nightly. The laptop's preview includes the quota card.
The adapter works with the stock text view too.

Quit T3 Code fully before switching builds. Run `T3CODE_STOCK=1 t3code`
to skip the preview once, or move the preview directory aside to disable it.
A different nightly automatically skips the preview. The installed package
and your T3 settings stay in place.
