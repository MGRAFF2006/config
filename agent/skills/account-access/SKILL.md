---
name: account-access
description: "Use for account setup, access troubleshooting or tasks that need the shared agent-access helper. Skip routine work in an already signed-in client."
---

# Shared account access

## Using accounts

Follow the [root permissions](../../AGENTS.md#permissions-and-boundaries) and
[personal workflow](../../workflows/personal.md). Reuse a working login.
Prefer supported automatic renewal. Check for an existing account before
registering. Verify that the intended account works for the requested task.
Tell Mathis what you created and flag any remaining step that needs him.

With central access, `agent-access run` executes the client on `homelab-dev`.
Check where the client needs its files and where it will save results.
`agent-access find SERVICE` returns names, IDs and URIs. Confirm the account
and exact item ID before acting.

Inject a needed field directly into a trusted client:

```bash
agent-access run --bind SERVICE_TOKEN=ITEM_ID:custom:api-token -- client-command
```

Fields: `username`, `password`, `totp`, or `custom:FIELD_NAME`. Multiple `--bind`
arguments support clients needing several fields. The child receives those
values; its stdout is not filtered, so do not echo, debug-log, or dump its env.
There is deliberately no command that prints a credential.

## Troubleshooting access

For the shared helper, use `agent-access status` or `agent-access doctor`.
Use `agent-access --local status` to check the current host without forwarding.
Check forge API access and noninteractive Git transport separately on the
target host. Success with one does not establish that the other works.

When the vault is locked, Mathis runs `agent-access unlock` in his private
terminal. Leave shared sessions in use by other tasks open. Use the runtime's
private input facility when requesting secrets. Keep values out of command
arguments. Revocation or account policy may require a new login. Websites
may need their own OAuth or MFA step. Use an agent-owned browser profile
and respect locks on human profiles.

## Enrolling a machine

Central clients use key-authenticated SSH with pinned host keys. This is
trusted same-user or root access. Keep the persistent session and encrypted
vault cache in owner-only storage outside the config repo on the central host.
New clients need an authorized SSH key and a private
`~/.config/agent-access/config.json` containing `{"host":"homelab-dev"}`
(directory 0700, file 0600). Keep the vault on the central host.

Initial enrollment uses `agent-access enroll homelab-dev` from Mathis's
private terminal. Verify unlocked status on both ends before reporting
readiness.
