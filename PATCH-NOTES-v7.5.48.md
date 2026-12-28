# AutoHire v7.5.48 — Core JD assessment reliability

## Main objective
This release prioritises the assessment engine and its consistency, not additional source-count claims.

## Evaluator changes
- Bumped evaluator cache version from eval-v5 to eval-v6 so previous evaluations are not reused.
- Rewrote scoring instructions to separate three independent decisions:
  1. skills fit,
  2. role relevance / career trajectory,
  3. apply eligibility (work country, authorisation and personal credentials).
- A US-remote location restriction no longer reduces the candidate's underlying skills-fit score. Unknown country eligibility displays `Eligibility unclear` / `Check eligibility`; explicit US-only restrictions display `Not eligible — location restriction`.
- A genuine contradicted critical job-skill requirement can still cap fitment at 49.
- A missing or unverified resume evidence phrase cannot support a `met` or `partially_met` gate. It is downgraded to `not_evidenced`, with an explanation.
- Added strict structure checks for requirement IDs, gate references, gate statuses, trajectory verdict, confidence and all seven score dimensions. Malformed or inconsistent model output is retried and then marked `Not evaluated`, not converted into a false zero.
- Weighted-score recomputation now preserves decimal dimension values until the final rounding step.
- Updated evaluator instructions to stop treating location/licensing uncertainty as poor skills fit.

## QA
- Added deterministic evaluator tests using mocked model responses. These test actual evaluator post-processing without depending on network or paid model/API calls.
- Cases include Remote US unknown eligibility, explicit US-only restriction, critical skill contradiction, unsupported evidence, missing score dimensions, invalid gate references and decimal score calculation.

## Not claimed
- This release does not prove the underlying LLM's judgement is perfect.
- It does not replace human review of high-stakes or regulated requirements.
- Live Z.AI model quality, external source JD extraction and end-to-end portal flows were not tested in this package.
