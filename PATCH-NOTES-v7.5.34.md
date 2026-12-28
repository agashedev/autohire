# AutoHire v7.5.34 — Portal Hub and access workspace

- Added a Portal Hub tab with one-click account/login and targeted job-search links for major Indian and international job portals.
- Added profile-oriented role and location search phrases for senior operations, BPO/BPM, CX, customer success, sales/revenue operations and transformation roles.
- Added an open-selected-searches action and copy-search action.
- Portal passwords are not collected or stored. Each portal controls its own authentication session.
- Existing Greenhouse, Lever and Ashby direct ATS search connectors remain unchanged.
- Documented that this is not universal SSO or a private-data connector. Automatic private account data retrieval requires portal-approved APIs/partner credentials or an explicit user-provided export.

Validation: Python compilation, inline JavaScript syntax checks, existing ATS tests, existing v7.5.32 regression tests and ZIP integrity. External portal sign-in/search pages are not authenticated or live-tested by this build.
