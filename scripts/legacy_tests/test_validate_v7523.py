#!/usr/bin/env python3
"""Test v7.5.23 validate_zai_key():
  1. bad key → 'expired' (401, real call to api.z.ai — auth checked before model)
  2. no key → 'unset'
  3. SIMULATED retired-model path: valid key + glm-4.6 rejected (HTTP 400),
     glm-5.4 accepted (200) → status 'bad-model', suggest 'glm-5.4'.
     (Monkeypatches urllib.request.urlopen — can't test this with a real key.)"""
import os, sys, io, json
sys.path.insert(0, "/home/z/my-project/scripts")
import urllib.request, urllib.error
import candidate_profile

# --- 1. bad key → expired (real call) ---
os.environ["ZAI_API_KEY"] = "sk-bad-key-12345-for-testing"
os.environ["ZAI_MODEL"] = "glm-5.4"
r = candidate_profile.validate_zai_key()
print(f"[bad key]     ok={r['ok']}  status={r['status']}")
assert r["ok"] is False and r["status"] == "expired", f"bad key → expired, got {r['status']}"
print("  [PASS] bad key → expired (401, auth checked before model)\n")

# --- 2. no key → unset ---
os.environ.pop("ZAI_API_KEY", None)
r2 = candidate_profile.validate_zai_key()
print(f"[no key]      ok={r2['ok']}  status={r2['status']}")
assert r2["ok"] is False and r2["status"] == "unset", f"no key → unset, got {r2['status']}"
print("  [PASS] no key → unset\n")

# --- 3. SIMULATED retired-model path (monkeypatch urllib) ---
class FakeOK:
    def __init__(self): self.status = 200
    def read(self): return b'{"choices":[{"message":{"content":"ok"}}]}'
    def getcode(self): return 200
    def __enter__(self): return self
    def __exit__(self, *a): pass

_orig = urllib.request.urlopen
calls = []
def fake_urlopen(req, timeout=None):
    body = req.data.decode("utf-8") if req.data else ""
    m = json.loads(body).get("model", "?") if body else "?"
    calls.append(m)
    if m == "glm-4.6":
        # simulate Z.ai rejecting the retired model with HTTP 400
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {},
                                     io.BytesIO(b'{"error":{"code":"400","message":"model not found"}}'))
    return FakeOK()
urllib.request.urlopen = fake_urlopen

os.environ["ZAI_API_KEY"] = "valid-key-simulated"
os.environ["ZAI_MODEL"] = "glm-4.6"
try:
    r3 = candidate_profile.validate_zai_key()
finally:
    urllib.request.urlopen = _orig

print(f"[bad model]   ok={r3['ok']}  status={r3['status']}")
print(f"              configured={r3.get('configured')}  suggest={r3.get('suggest')}")
print(f"              detail={r3['detail'][:110]}...")
print(f"              models probed (in order): {calls}")
assert r3["ok"] is False, "retired model should NOT be ok"
assert r3["status"] == "bad-model", f"retired model → bad-model, got {r3['status']}"
assert r3["configured"] == "glm-4.6", f"configured should be glm-4.6, got {r3.get('configured')}"
assert r3["suggest"] == "glm-5.4", f"suggest should be glm-5.4, got {r3.get('suggest')}"
assert calls[0] == "glm-4.6" and "glm-5.4" in calls, f"should probe glm-4.6 then fall back to glm-5.4, got {calls}"
print("  [PASS] retired model → bad-model, suggests glm-5.4 (key isolated from model)\n")

print("VALIDATE-KEY v7.5.23 TESTS PASSED")
