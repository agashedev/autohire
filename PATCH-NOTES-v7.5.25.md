# AutoHire v7.5.25 — Free AI prototype edition

- Replaced Z.AI paid-credit dependency with Google Gemini Developer API (Gemini 2.5 Flash).
- Uses Gemini Google Search grounding for live job discovery.
- Existing engine calls remain compatible through the legacy adapter names.
- Configure `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-2.5-flash` in the root `.env`; no Z.AI key or credits are required.
- Get a key at https://aistudio.google.com/apikey.
- Google free-tier availability and quotas are controlled by Google and may change. The free tier may use submitted content to improve Google products; do not use sensitive candidate data for commercial workloads until provider terms and privacy requirements are reviewed.
- Job discovery requires Gemini Search grounding; individual results are still filtered by AutoHire's direct-posting URL rules and JD fetcher.
- This package has passed static compilation and mocked adapter tests; live Google API operation requires the user to add their own Gemini key and has not been authenticated from this build environment.
