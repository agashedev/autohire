# QA results — v7.5.45

Static checks and regression tests are run during packaging. They do not represent a live crawl of every job provider.

Coverage and fitment regression checks include:
- New feed adapter presence and pagination
- Optional API provider query fan-out
- No hard title-family discard in discovery
- Wider evaluation shortlist and concurrent JD retrieval
- Legacy score alias normalization
- Missing score dimensions become explicit evaluation failure, not 0%
- Customer Success and CX target families included in evaluator context
- Evaluator cache version bumped to prevent stale scoring reuse

Live external API responses, API quota behaviour, portal-authenticated extraction, and a real Zenoti re-evaluation are not verified in this package.
