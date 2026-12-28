# AutoHire v7.5.26 — Live Search Reliability & Status Fix

## Fixed
- Gemini Google Search grounding results are now extracted from both model JSON and `groundingMetadata.groundingChunks`; previously valid Google Search results could be lost when Gemini returned citations/grounding links outside the requested JSON array.
- Search adapter reports a clear error when Google Search returns no extractable links instead of silently returning an empty list.
- Live discovery uses a smaller concurrency and request budget suitable for a free-tier prototype (up to 18 targeted searches, 2 concurrent).
- Live-search diagnostics now record attempted/successful/failed queries, raw results, accepted direct postings, filtered links and sample errors.
- Zero usable postings now ends as `partial` with an explanation, not a misleading successful completion.
- If posting links are found but no usable JD text can be fetched, AutoHire reports that as a partial result.
- Dashboard status now displays live-search and JD-fetch counts. Deep Match result heading distinguishes the existing Test pool from newly discovered Live-search postings.
- Launcher now checks `GEMINI_API_KEY` instead of the obsolete `ZAI_API_KEY`; default model is `gemini-3.5-flash-lite`.
- Preserved existing UI, Quick Match dashboard and separate Deep Match evaluation panel.

## Validation
- Python syntax compilation and mocked unit tests included with this package.
- Live Google API/search cannot be authenticated from the build environment; actual results still depend on Google's free-tier availability, account quota, network access and current job postings.
