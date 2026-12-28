# AutoHire v7.5.55 QA results

## Passed in this build environment
- 11 focused lifecycle, startup, Portal Hub, sample isolation and duplicate-vacancy regression tests passed.
- 81 Python source files parsed successfully (one existing SyntaxWarning in `scripts/04_build_tool.py`; no syntax failure).
- All 7 inline JavaScript blocks passed `node --check`.
- Canonical duplicate test passed: tracking/query variants of the same LinkedIn vacancy collapse to one result, and an eligible record wins over its ineligible duplicate.
- Local server smoke test: `/ping`, `/api/config`, `/api/search-sources`, `/api/portals/status`, and `/AutoHire.html` returned HTTP 200; graceful `/shutdown` returned success.

## Not represented as verified
- Windows Job Object process-tree termination was source-checked but cannot be exercised in this Linux environment. On Windows, close the AutoHire console window after closing the AutoHire browser tab/window.
- External portal authentication and portal-specific authorised search feeds were not tested. Portal Hub distinguishes saved browser login profiles from live search integration; login alone does not connect a portal to job discovery.
- Live provider availability, Gemini credentials, and candidate-specific AI quality depend on the user's environment and configured provider. The local app starts without a Gemini key, but Gemini-powered evaluation/tailoring still needs a valid key.
