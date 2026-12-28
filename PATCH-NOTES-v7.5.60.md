# AutoHire v7.5.60

1. **"Jobs fetched: 2026-11-28" explained and fixed.** That header date belonged to the old built-in sample list, not your live searches (which ran later).
   The header now shows **"Last live search: <date time>"** from your latest results, and says so if you have not searched yet.
2. **Coverage is now stated honestly** — results show where the evaluated jobs came from (by portal) and `INDIAN-PORTALS.md` explains what AutoHire cannot see
   and the recommended set-up (daily portal alerts for your cities/remote → Alert import).
3. **Portal login use (your request).** Not built as unattended searching through your accounts (terms violation + account-restriction risk — see INDIAN-PORTALS.md).
   Built instead: opt-in **Capture this page** — one click reads the page you have open in your own signed-in portal window (list pages and single-job pages,
   including the full description), throttled (15 s, daily cap), with no automated clicking/scrolling/paging. Off by default: `AUTOHIRE_ENABLE_PAGE_CAPTURE=1`.
4. Imported/captured jobs keep their posted date and full description into evaluation.
Tests: `test_v7560_capture.py`, extended `test_v7558_ui.py` (28/28 files pass offline). The Playwright part that reads a real portal page (`portal_browser.py`)
was tested only against a simulated browser — it has not been run on real LinkedIn/Naukri pages, and those sites' markup can change.
