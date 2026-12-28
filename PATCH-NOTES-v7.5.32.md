# AutoHire v7.5.32 — evaluation speed, freshness and integration

- Live search shortlist is capped at 30 after title relevance ranking; specialist technical titles are excluded for non-technical career profiles.
- JD evaluation runs with three concurrent workers instead of a single serial loop.
- New job results retain original posting date and discovery timestamp.
- Progress UI shows shortlist size and run start timestamp.
- Newly accepted live matches merge into the main Jobs dashboard; dashboard statistics are re-rendered immediately.
- Bundled snapshot/demo jobs are retired from the active list once fresh qualifying results arrive; tracked applied/skipped records and prior fresh discoveries are retained.
- CV Help and Interview Prep now show the Deep Match assessment, strengths and gaps for the selected new vacancy.
- Selector choices are preserved when fresh results update.
- Smart-fit/tailoring detail is collapsed by default.

Validation: compile and static UI checks plus deterministic unit tests are run in this package. Live external API behavior remains dependent on the user's network and Gemini quota.
