# AutoHire v7.5.67
1. **Fixed:** the paid-API request budget was filled in build order. With two locations and SearchApi + RapidAPI + Apify keys, only Naukri and LinkedIn were requested. Sources now take turns.
2. **New "Jobs by site" page** (`download/job-sites.html`, button on the main page): 18 sites, openings from the last search under each, and a search link per site.
3. Monster.com, NaukriGulf and Bayt links are now recognised.

Limits: listings cover only what the configured sources returned, not each site's full inventory. The site search links were not tested against the live sites. `scripts/08_build_v2.py` is older than `download/AutoHire.html`, so the button was added to the HTML only; re-running the builder would overwrite it.
