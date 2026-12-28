# AutoHire v7.5.41 — Portal Hub, login visibility and search diagnostics

- Fixed the Portal Hub stylesheet being injected into a resume-print template string instead of the actual AutoHire page stylesheet. This caused the scattered, unstyled layout shown in the screenshot.
- Added a session summary and per-portal states: signed-in indicator detected, login required, browser open but not verified, saved profile, or not connected.
- Added local status heartbeat files from each managed portal browser and automatic dashboard refresh while the Portal Hub is open.
- Login state is deliberately conservative: a browser window being open or a profile folder existing is not treated as proof of authentication. A visible sign-out/account indicator is used as the positive heuristic; sites with different account UI may remain 'not verified'.
- Changed launch order to use bundled Playwright Chromium first and enabled Chromium sandboxing, avoiding the branded Chrome/Edge --no-sandbox warning where supported. This warning itself is not proof of an Indeed-specific login failure.
- Search progress now separates raw aggregator listings, unique source jobs, role-family gate rejections and jobs actually evaluated.
- The search evaluator remains evidence-based; no score thresholds were lowered or inflated.
