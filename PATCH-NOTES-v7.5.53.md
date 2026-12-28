# AutoHire v7.5.53 — completion and result-rendering hardening

- Separates server transport/polling failures from UI rendering exceptions.
- Terminal server states now always stop polling, even if a result card fails to render.
- Adds safe string normalization for dynamic job, company, location and source values.
- Guards aggregator-source and evaluation-array rendering against unexpected response shapes.
- Normalizes searchable job fields to prevent structured provider data from breaking dashboard filters.
- Keeps generated HTML and its source generator in sync.

This release addresses the false-running status and hardens the result rendering path. It does not claim every public job source or external portal is continuously available.
