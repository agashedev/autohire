# AutoHire v7.5.54 — lifecycle, optional-key and Portal Hub hardening

- Portal browser shutdown now terminates each tracked portal worker and its full child process tree (including Playwright Node/browser descendants) when the server receives its graceful shutdown request.
- Ctrl+C server shutdown now runs the same child-process cleanup.
- Gemini API key is optional at launch; a missing key no longer blocks the local app startup. AI-dependent actions still require a valid configured provider key.
- Hardened candidate-personalization and resume-skill matching against structured/non-string evidence values that could throw `s.replace is not a function`.
- Portal Hub now shows live profile/browser state and provides Login/Open Profile actions using the existing local portal-session endpoints. It explicitly distinguishes a saved login profile from live job-search integration.
- Sample/test pool results remain isolated from live dashboard jobs and CV Help/Interview Prep selectors.
- Removed bundled virtual environment and local `.env` secrets from the release archive; dependencies are installed into a fresh local `.venv` by the launcher.

## Verification boundary
Automated source-level regression tests and syntax checks are included. A real Windows browser-close / console-close test and external portal authentication test still require execution on the target Windows machine; no claim is made that external portals are connected to search.
