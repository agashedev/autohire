# AutoHire v7.5.33 — results stability and dashboard snapshot fix

- Job assessment cards are rendered only once when a run reaches a terminal state. Polling no longer replaces the list every few seconds and collapses an expanded card.
- A new live-search run clears the active dashboard snapshot before searching. Only user-tracked Applied/Skipped records are retained; old bundled/demo vacancies no longer inflate the dashboard when the new search returns zero.
- Sample jobs are explicitly labelled as a system test, separate from live vacancy search.
- Updated visible result headings and progress labels to clearer language.
- This is a UI/state correction, not a claim that search coverage or AI matching has been fully validated. External live API and portal coverage still require separate testing.
