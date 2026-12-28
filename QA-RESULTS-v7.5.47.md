# QA — v7.5.47

Automated checks cover:
- Python compilation
- Existing search coverage and fitment regression suite
- Source registry uses actual configured ATS board slug counts
- Remotive adapter and provider reporting are present
- Optional Adzuna/Jooble are shown as conditional rather than always active
- Login-required portals are not falsely represented as searched
- Portal Hub contains all three requested source checklists
- ZIP integrity

Live network requests to every provider and authenticated portal ingestion were not tested during packaging.
