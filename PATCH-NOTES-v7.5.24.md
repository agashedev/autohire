# AutoHire v7.5.24 – Prototype Search Fix

## Purpose
Prioritize a working prototype workflow over production hardening.

## Changes
1. Retired the old Z.ai CLI resolver as an explicit compatibility guard. AutoHire's active AI calls use HTTP and do not require Node.js/npm/z-ai CLI.
2. Replaced the derived `/functions/invoke` web-search request with the documented Z.AI chat-completions MCP integration (`server_label: mcp code`, `allowed_tools: webSearchPrime`).
3. Normalizes search output into the list shape expected by `job_search.py`, filters invalid URLs and duplicate postings, and returns a clear error if structured results cannot be parsed.

## Important
- This change addresses the source-level integration mismatch; a real live search still requires a valid ZAI_API_KEY, network access, and an account/model with the MCP web-search capability enabled.
- It does not claim a live Z.AI call was executed during packaging.
- Existing UI and other modules are unchanged.
