# AutoHire v7.5.49 — Source visibility, portal truth and search status stability

- Fixed non-string date/status handling in Deep Match polling/rendering. This prevents `.replace()` from crashing when API fields are null, numeric, or another type.
- Dashboard counters now mean Jobs, Saved, Applying, Applied, Skipped. The prior Eligible/Strong/Apply+ counters were overlapping classifications and Tracked was not a meaningful user action.
- Simplified source coverage display: source name, category and implementation/API-key state only. Removed repeated verbose portal explanations from the rendered list.
- Portal destinations remain visibly separate from active search connectors. Saved browser profiles are not represented as searchable connections.
- Source registry status labels now say implemented/API key required rather than imply independent live verification.
