# AutoHire v7.5.55

- Added canonical vacancy identity based on normalized URL (without tracking/query strings) with company/title/location fallback.
- Deduplicates evaluation output before eligibility/fitment grouping, preventing one vacancy from being repeated in the suitable list and the excluded list.
- Uses the same canonical identity when merging live matches into the dashboard.
- Clarified Windows shutdown behavior in the server console. Close the black AutoHire console to trigger the Job Object process-tree cleanup.
- Retained sample-job isolation and truthful portal integration status.
