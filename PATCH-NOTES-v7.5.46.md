# AutoHire v7.5.46 — Eligibility disclosure and fit/eligibility separation

- Real-time discovery remains the default; deep search is an optional supplementary mode. This release does not yet implement a durable resumable crawler/queue or portal-authenticated ingestion.
- For Remote US roles without explicit country eligibility, the evaluator now labels eligibility as unclear and displays a one-line warning: Remote US does not establish India eligibility; confirm with employer.
- Unknown work-country eligibility no longer automatically marks the underlying skills fit as a mismatch or caps it at 49. Skills fit and apply-readiness are separate.
- Explicit US-only restrictions remain a hard eligibility block, but the underlying fit score is preserved as a skills-fit measure.
- The job card shows the eligibility reason directly, without requiring the user to expand the analysis.
- Credential requirements are also disclosed separately; managing licensed agents is not treated as holding a personal licence.
- This package does not yet make every portal's authenticated listings searchable. That requires provider-specific permitted integrations and a durable per-user portal connector.
