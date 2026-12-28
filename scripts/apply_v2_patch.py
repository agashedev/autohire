#!/usr/bin/env python3
# Applies the V2 resume-engine patch into scripts/08_build_v2.py.
# - Reads the user-supplied patch from /tmp/patch_files/AutoHire_Resume_Engine_Fix.js
# - Adds an EXCLUDED_COMPANIES list (Ironman) + filters it in the two V2 builders
# - Saves the modified patch as scripts/resume_engine_v2_patch.js (persisted artifact)
# - Injects it before init() in the HTML_DOC raw string (idempotent via sentinel)
# The patch text is inserted verbatim into the Python raw string (r"""..."""), so JS
# escapes (\n, \\b, ${...}) are preserved literally — no Python interpretation.
import re, sys, pathlib
from pathlib import Path

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_PATCH = pathlib.Path("/tmp/patch_files/AutoHire_Resume_Engine_Fix.js")
PATCH_ARTIFACT = ROOT / "scripts/resume_engine_v2_patch.js"
BUILDER = ROOT / "scripts/08_build_v2.py"

patch = SRC_PATCH.read_text(encoding="utf-8")

# --- modification 1: EXCLUDED_COMPANIES block before section 1 ---
EXCLUDED_BLOCK = (
    "// ---------- 0. Explicitly excluded employers (user-controlled) ----------\n"
    "// Employers the candidate has marked to omit from tailored output. The engine\n"
    "// respects this list rather than carrying every source entry forward. Edit this\n"
    "// list in scripts/resume_engine_v2_patch.js (then rebuild) to control which roles\n"
    "// appear in tailored output.\n"
    "const EXCLUDED_COMPANIES = [/Iron\\s*Man\\s*Lifestyle/i, /\\bIML\\b/i];\n"
    "function isExcludedCompany(name){ if(!name) return false; return EXCLUDED_COMPANIES.some(re=>re.test(String(name))); }\n\n"
)
anchor1 = "// ---------- 1. PDF.js extraction that preserves visual lines ----------"
assert patch.count(anchor1) == 1, f"anchor1 count = {patch.count(anchor1)}"
patch = patch.replace(anchor1, EXCLUDED_BLOCK + anchor1, 1)

# --- modification 2: filter in clientTailorResumeV2 (uses "the employer") ---
anchor2 = ('const profile = parseResumeV2(resumeText);\n'
           '  if (profile.errors.length) {\n'
           '    throw new Error(profile.errors.join(" "));\n'
           '  }\n'
           '  const title = cleanTitle(job);\n'
           '  const company = job.company || "the employer";')
filter_line = '  profile.experience = profile.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.title));\n'
assert patch.count(anchor2) == 1, f"anchor2 count = {patch.count(anchor2)}"
patch = patch.replace(anchor2,
                      'const profile = parseResumeV2(resumeText);\n' + filter_line +
                      '  if (profile.errors.length) {\n'
                      '    throw new Error(profile.errors.join(" "));\n'
                      '  }\n'
                      '  const title = cleanTitle(job);\n'
                      '  const company = job.company || "the employer";', 1)

# --- modification 3: filter in clientCoverLetterV2 (uses "your organization") ---
anchor3 = ('const profile = parseResumeV2(resumeText);\n'
           '  if (profile.errors.length) throw new Error(profile.errors.join(" "));\n'
           '  const title = cleanTitle(job);\n'
           '  const company = job.company || "your organization";')
assert patch.count(anchor3) == 1, f"anchor3 count = {patch.count(anchor3)}"
patch = patch.replace(anchor3,
                      'const profile = parseResumeV2(resumeText);\n' + filter_line +
                      '  if (profile.errors.length) throw new Error(profile.errors.join(" "));\n'
                      '  const title = cleanTitle(job);\n'
                      '  const company = job.company || "your organization";', 1)

# sanity: no triple double-quotes (would close the Python raw string)
assert '"""' not in patch, "patch contains triple double-quotes — would break the raw string"

PATCH_ARTIFACT.write_text(patch, encoding="utf-8")
print(f"saved modified patch -> {PATCH_ARTIFACT} ({len(patch)} bytes)")

# --- inject before init() in the builder (idempotent) ---
SENTINEL_START = "// === RESUME ENGINE V2 PATCH (v14) ==="
SENTINEL_END = "// === END RESUME ENGINE V2 PATCH (v14) ==="
py = BUILDER.read_text(encoding="utf-8")

marker = "})();\n\ninit();\n</script>"
assert py.count(marker) == 1, f"init marker count = {py.count(marker)}"

if SENTINEL_START in py:
    # strip any previous injection (between sentinels, inclusive) so we can re-run cleanly
    py = re.sub(re.escape(SENTINEL_START) + r".*?" + re.escape(SENTINEL_END) + r"\n*", "", py, flags=re.S)
    print("removed previous patch injection (re-running)")

block = SENTINEL_START + "\n" + patch + "\n" + SENTINEL_END
py = py.replace(marker, "})();\n\n" + block + "\n\ninit();\n</script>", 1)
BUILDER.write_text(py, encoding="utf-8")
print(f"injected patch into {BUILDER}")
print("done.")
