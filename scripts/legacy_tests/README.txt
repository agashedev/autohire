Z.ai/GLM-era tests retired in v7.5.56. They exercise a provider (Z.ai) that AutoHire no longer uses and are not run by run_all_tests.py.
Also retired in v7.5.56:
- test_force_restart.py / test_selfheal.py: hard-coded to the original author's machine (/home/z/my-project, fixed ports, live LLM key).
- test_v7526_search.py: asserts the old multi-query search design; discovery is now one combined feed pass.
Replacements: test_v7556_*.py (offline, mocked LLM, no machine-specific paths).
