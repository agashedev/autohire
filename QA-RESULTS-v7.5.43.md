# v7.5.43 QA results

- 69 Python files compiled with no compile errors (one pre-existing SyntaxWarning in legacy scripts/04_build_tool.py:408).
- 9 regression scripts passed:
  - v7.5.43 portal and evaluation tests
  - v7.5.35 portal/CV-prep tests updated to current portal count/version
  - v7.5.38 reported issue tests updated to current version
  - v7.5.32 performance tests updated for configurable concurrency
  - v7.5.41 Portal Hub tests
  - v7.5.40 search coverage tests
  - v7.5.36 eligibility tests
  - v7.5.29 ATS tests
  - search concurrency tests
- 3 embedded JavaScript blocks passed Node syntax validation.
- ZIP integrity verified; .env and runtime portal profiles excluded.
- Not verified: actual speed on user's Gemini quota/network, live API results, actual authenticated portal job extraction. Current portal profiles persist logins but do not feed private listings into search.
