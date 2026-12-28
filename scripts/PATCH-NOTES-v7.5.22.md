# AutoHire — v7.5.22 (self-diagnosing Validate-key badge)

v7.5.21 added the "Validate key" button + `/api/validate-key` endpoint, and they
work — but the badge's failure message was too vague: any problem showed
`✗ request failed`, which doesn't tell you *why*. "Not able to validate the key"
turns out to mean one of three very different things, and v7.5.22 makes the badge
say exactly which one.

## What the badge now shows

The badge first calls `/ping` to confirm the server is up and read its version,
then calls `/api/validate-key`. So it can now distinguish:

| Badge | Means | Fix |
|---|---|---|
| `✓ key valid (server v7.5.21)` | Server is v7.5.21 AND the key works | None — run Deep Match |
| `✗ key expired (401) (server v7.5.21)` | Validation is **working** — your key is bad | Get a new key at https://z.ai/manage-apikey/apikey-list, paste into `.env`, restart |
| `✗ key not set (server v7.5.21)` | `.env` has no `ZAI_API_KEY=` line | Add it + restart |
| `✗ no endpoint (HTTP 404, server v7.5.20)` | **The running server is the OLD v7.5.20** — `/api/validate-key` didn't exist before v7.5.21 | Extract v7.5.22 + run `start-windows.bat` (force-restarts the old server), then reload |
| `✗ server not running` | You opened `AutoHire.html` directly (`file://`) or the server crashed | Run `start-windows.bat`, then open `http://localhost:8000` |
| `✗ Z.ai unreachable (server v7.5.21)` | Server up, key sent, but your network can't reach api.z.ai | Check firewall/proxy/VPN |

## The most likely cause of "not able to validate"

If you extracted v7.5.21 but the badge says `✗ no endpoint (HTTP 404, server
v7.5.20)`, the launcher did **not** force-restart — the old v7.5.20 server is
still serving on port 8000, so the new endpoint isn't there. v7.5.22's badge
tells you this in plain English with the server version, instead of a generic
"request failed". The fix is the same: close any open server window, extract
v7.5.22, run `start-windows.bat`, then reload the page at `http://localhost:8000`
(not via file://).

## Carried forward

Everything from v7.5.21 (`/api/validate-key` endpoint, `validate_zai_key()`,
`_load_env` override, key fingerprint in `/api/config`), v7.5.20 (force-restart
launcher, version stamp), v7.5.19 (concurrent search, 25 s cap, fail-fast).

## Verified

- Badge calls `/ping` then `/api/validate-key`; handles 404 (old server), network
  failure (file://), 401 (expired key), and valid key.
- E2E: 27/27 PASS.
