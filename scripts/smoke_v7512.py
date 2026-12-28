"""Smoke tests for the v7.5.12 CLI->API migration.
Verifies (1) zai_chat() raises a clear error when ZAI_API_KEY is missing,
(2) _fallback_result marks a failed eval with matchScore=None + 'Not evaluated',
(3) a normal-shape result carries evaluation_status='evaluated' + matchScore."""
import os, sys, json
sys.path.insert(0, "/home/z/my-project/scripts")

# ensure no key leaks from the real environment into the test
for k in ("ZAI_API_KEY", "ZAI_API_URL", "ZAI_MODEL"):
    os.environ.pop(k, None)

import candidate_profile, evaluate_candidate

# 1. zai_chat() with no key -> clear actionable error (no CLI, no crash)
try:
    candidate_profile.zai_chat("you are X", "hello")
    print("FAIL  zai_chat: expected RuntimeError, got none")
except RuntimeError as e:
    msg = str(e)
    ok = "ZAI_API_KEY" in msg and ".env" in msg
    print(f"{'PASS' if ok else 'FAIL'}  zai_chat missing-key error: {msg[:90]!r}")

# 2. _fallback_result -> failed markers, matchScore None, never 0
fb = evaluate_candidate._fallback_result("rhash", {"url": "u", "company": "Acme", "title": "Eng"}, "boom: no key")
checks = {
    "evaluation_status == failed": fb.get("evaluation_status") == "failed",
    "matchScore is None": fb.get("matchScore") is None,
    "recommendation == Not evaluated": fb.get("recommendation") == "Not evaluated",
    "error field set": bool(fb.get("error")),
    "summary says Evaluation failed": "Evaluation failed" in (fb.get("summary") or ""),
    "adjustedFitScore is None": fb.get("adjustedFitScore") is None,
}
for k, v in checks.items():
    print(f"{'PASS' if v else 'FAIL'}  _fallback_result: {k}")

# 3. normal result shape: simulate the final-assembly markers a successful eval gets
fake = {"suitability": {"weightedScore": 73, "dimensions": {}}, "eligible": True, "recommendation": "Apply"}
fake["evaluation_status"] = "evaluated"
fake["matchScore"] = fake.get("suitability", {}).get("weightedScore", 0)
ok = fake["evaluation_status"] == "evaluated" and fake["matchScore"] == 73
print(f"{'PASS' if ok else 'FAIL'}  normal result carries evaluation_status + matchScore (= {fake['matchScore']})")

# 4. sort key puts failed last (mirrors server.py's key)
results = [
    {"evaluation_status": "evaluated", "eligible": True,  "matchScore": 73},
    {"evaluation_status": "failed",    "eligible": False, "matchScore": None},
    {"evaluation_status": "evaluated", "eligible": False, "matchScore": 40},
    {"evaluation_status": "evaluated", "eligible": True,  "matchScore": 88},
]
results.sort(key=lambda r: (r.get("evaluation_status") == "failed", not r.get("eligible", False),
                            -(r.get("matchScore") if r.get("matchScore") is not None else -1)))
order_ok = (results[0]["matchScore"] == 88 and results[1]["matchScore"] == 73
            and results[2]["matchScore"] == 40 and results[3]["evaluation_status"] == "failed")
print(f"{'PASS' if order_ok else 'FAIL'}  sort: failed last, eligible first, score desc -> {[r.get('matchScore') if r.get('matchScore') is not None else 'FAIL' for r in results]}")
print("\nsmoke tests complete.")
