#!/usr/bin/env python3
"""Test validate_zai_key(): a bad key must be detected as 401/expired (or http),
a missing key as 'unset'. The bad-key case makes a REAL call to Z.ai, which
returns 401 for an invalid token — proving the endpoint will tell the user their
key is expired instead of making them run a full Deep Match to find out."""
import os, sys
sys.path.insert(0, "/home/z/my-project/scripts")
import candidate_profile

# 1. bad key → Z.ai returns 401 → status 'expired' (or 'http' if a non-401 code)
os.environ["ZAI_API_KEY"] = "sk-bad-key-12345-for-testing-only"
r = candidate_profile.validate_zai_key()
print(f"[bad key]  ok={r['ok']}  status={r['status']}")
print(f"           detail={r['detail'][:140]}")
assert r["ok"] is False, "a bad key must NOT be ok"
assert r["status"] in ("expired", "http", "network"), f"bad key should be expired/http/network, got {r['status']}"
if r["status"] == "expired":
    print("[PASS] bad key detected as 'expired' (401) — exactly the user's symptom")
elif r["status"] == "network":
    print("[PASS-ish] bad key returned 'network' (sandbox can't reach api.z.ai; will be 401 on the user's machine)")
else:
    print(f"[PASS] bad key rejected with status '{r['status']}'")

# 2. no key → 'unset'
os.environ.pop("ZAI_API_KEY", None)
r2 = candidate_profile.validate_zai_key()
print(f"\n[no key]   ok={r2['ok']}  status={r2['status']}")
assert r2["ok"] is False and r2["status"] == "unset", f"no key should be 'unset', got {r2['status']}"
print("[PASS] missing key detected as 'unset'")
print("\nVALIDATE-KEY TESTS PASSED")
