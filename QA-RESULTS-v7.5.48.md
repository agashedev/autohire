# QA results — AutoHire v7.5.48

## Deterministic evaluator QA
The core evaluator pipeline was run against mocked model outputs to isolate and verify server-side rules.

Covered cases:
1. Remote US without India eligibility confirmation preserves skills fit and shows an eligibility warning.
2. Explicit US-only restriction blocks applying but preserves the separate skills-fit score.
3. Contradicted critical job-skill requirement caps fitment at 49.
4. Unsupported resume evidence is removed and confidence downgraded.
5. A gate marked met without resume evidence is downgraded to not_evidenced.
6. Invalid requirement/gate references are rejected.
7. Missing score dimensions are rejected.
8. Decimal weighted score calculation is consistent.
9. Evaluator cache version is bumped.

These tests validate deterministic post-processing, not the model's semantic accuracy or live API reliability.
