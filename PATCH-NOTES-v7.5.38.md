# AutoHire v7.5.38 — Portal startup + dashboard/CV workflow repair

## Fixes based on the v7.5.37 screenshots
- **Portal browser dependency:** Windows launcher now creates a private `.venv`, installs `requirements.txt` (which includes Playwright), installs the Chromium browser runtime, and launches the server using that same environment. This directly addresses `ModuleNotFoundError: No module named 'playwright'` without requiring manual terminal commands.
- **Portal layout:** compact five-column desktop grid, reduced card height, consistent flex layout and responsive breakpoints. All portal actions remain visible on each card.
- **Live search polling error:** cover-letter bullet rendering now accepts structured bullet objects and plain strings; strength rendering also safely normalizes objects. This prevents `.replace is not a function` when the evaluator returns structured evidence.
- **CV Help fallback:** if a pre-generated tailored artifact is absent, CV Help uses the active resume to generate the tailored preview and downloads rather than showing only the pre-generated-artifact notice.
- Server version bumped to 7.5.38.

## Validation
- Regression assertions for each screenshot-reported root cause.
- Python compile across project scripts.
- Embedded JavaScript syntax checks.
- ZIP integrity.
- No live portal login can be asserted from this offline build environment. First launch downloads the Playwright Chromium runtime and therefore needs internet access.
