# AutoHire v7.5.59 — your location priorities

**Priorities now built in** (edit in `config/candidate_defaults.json` → `locationPreferences`):
1. **Remote** that can be managed from Delhi, India · 2. **Hybrid** · 3. on-site in **Noida, Delhi, Hyderabad, Visakhapatnam, Nagpur, Ahmedabad** ·
then NCR neighbours (Gurugram, Ghaziabad, Faridabad, Greater Noida…) · other Indian cities (shown as "relocation", never auto-rejected).
**Abroad**: kept only when remote, flagged **"confirm with recruiter you can work from India"** (status *Check eligibility*), capped at ~25 % of
the evaluation slots so they cannot crowd out Indian jobs. On-site abroad roles are dropped before evaluation (set `AUTOHIRE_FOREIGN_POLICY=include` to keep them).
If a posting explicitly allows worldwide / India-based work, the flag is removed; if it says US-only, it is excluded (existing rule).

* Every job card shows a coloured location-fit chip (green = your top tier … orange = abroad remote).
* New default sort **"Best fit + my location priority"** (score + a small bonus by tier; the plain score sort is still available).
* Search ranking, evaluation shortlist and the AI prompt all use the same priorities, so the AI also states relocation as a gap instead of guessing.
* Tests: `test_v7559_locations.py` (+ UI check). Not yet run against live data.
