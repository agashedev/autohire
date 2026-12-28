# AutoHire v7.5.36 — Work eligibility and regulated credentials

## Fixed
- Added server-side work-country eligibility checks. `Remote US` is not treated as worldwide remote; without an explicit global/India permission it is marked `Eligibility unclear` and withheld from the apply-ready shortlist. Explicit US residency/work-location restrictions conflict with an India-based candidate and are marked `Not eligible`.
- Added mandatory personal regulated-credential checks for explicit licence/certification requirements. Managing or leading licensed agents is not treated as holding a personal licence.
- Added separate eligibility status and transparent work-country/licence evidence in each result. Excluded/unclear jobs are visible in a collapsed Excluded section rather than silently disappearing.
- Kept the eligibility decision separate from the capability assessment; the existing hard-gate score cap and recommendation guard remain in force.
- Bumped evaluator cache version so previous evaluations are not reused.

## Validation
- Python compilation: passed.
- Existing Portal/CV/Interview regression tests: passed.
- New eligibility tests: US-only vs worldwide remote, Remote US ambiguity, personal licence vs managing licensed agents, personal licence evidence, and apply-ready exclusion: passed.
- Live employer/ATS content and actual external portal sessions are not claimed as tested in this package.
