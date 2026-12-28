#!/usr/bin/env python3
# Applies the section-aware resume patch into scripts/08_build_v2.py.
# - Reads the user-supplied sections patch from /tmp/sections_patch/AutoHire_Resume_Sections_Fix.js
# - Adds 3 guards to its clientTailorResume: EXCLUDED_COMPANIES filter, cleanProfile call,
#   stop-on-failure throw on critical warnings (no name / no experience)
# - Saves the modified patch as scripts/resume_engine_sections_patch.js (persisted artifact)
# - Injects it before init() (AFTER the V2 patch block) with its own sentinel so the
#   new parseResume/clientTailorResume/detectResumeName override the V2 aliases.
# Patch text is inserted verbatim into the Python raw string (JS escapes preserved).
import re, pathlib
from pathlib import Path

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path("/tmp/sections_patch/AutoHire_Resume_Sections_Fix.js")
ART = ROOT / "scripts/resume_engine_sections_patch.js"
BUILDER = ROOT / "scripts/08_build_v2.py"

patch = SRC.read_text(encoding="utf-8")
assert '"""' not in patch, "patch contains triple double-quotes — would break the raw string"

# mod: insert 3 guards after `const P = parseResume(rt);` in clientTailorResume
anchor = '  const P = parseResume(rt);\n  const title = cleanTitle(j);\n  const company = j.company || "the company";'
guards = (
    '  const P = parseResume(rt);\n'
    '  P.experience = P.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.position));\n'
    '  cleanProfile(P);\n'
    '  enhanceSections(P, rt);\n'
    '  const critical = P.warnings.filter(w => /name could not|No employment entries/i.test(w));\n'
    '  if (critical.length) throw new Error(critical.join("; "));\n'
    '  const title = cleanTitle(j);\n'
    '  const company = j.company || "the company";'
)
assert patch.count(anchor) == 1, f"clientTailorResume anchor count = {patch.count(anchor)}"
patch = patch.replace(anchor, guards, 1)

# mod 2: insert enhanceSections post-processor before clientTailorResume.
# Re-splits education vs certifications (cert-keyword lines that landed under Education),
# recovers inline "Systems [& Tools] worked on: ..." and "Languages: ..." lines the
# section-heading parser missed. Never invents content — only reclassifies source text.
ENHANCE = r'''// section post-processor: re-split education/certifications, recover inline tools + languages
function enhanceSections(P, rt){
  // clean the contact: keep only email/phone/linkedin, drop title-tag noise glued by PDF extraction
  if(P.contact){
    const parts=[];
    const em=P.contact.match(/[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}/); if(em)parts.push(em[0]);
    const ph=P.contact.match(/\+?\d[\d\s().-]{7,}\d/); if(ph)parts.push(ph[0].trim());
    const li=P.contact.match(/(https?:\/\/)?(www\.)?linkedin\.com\/[^\s|]+/i); if(li)parts.push(li[0]);
    if(parts.length)P.contact=parts.join(" | ");
  }
  const certRe=/\b(six sigma|lean six sigma|yellow belt|green belt|black belt|pmp|prince2|scrum|certified|certification|license|licence|workshop|mastermind|training|development programme|development program)\b/i;
  const degreeRe=/\b(mba|pgdm|pgdbm|b\.?\s?sc|bachelor|master|b\.?\s?com|b\.?\s?a|m\.?\s?sc|m\.?\s?com|ph\.?\s?d|diploma|graduation|post.?graduate|university|college|institute)\b/i;
  const moved=[];
  P.education=(P.education||[]).filter(line=>{ if(certRe.test(line)&&!degreeRe.test(line)){moved.push(line);return false;} return true; });
  if(moved.length) P.certifications=[...moved, ...(P.certifications||[])];
  if(!(P.tools&&P.tools.length)){
    const tm=(rt||"").match(/(?:systems?\s*(?:and|&)?\s*tools?|systems?|tools?)\s+(?:worked\s+on|worked|used)\s*[:\-]\s*([^\n]+)/i);
    if(tm) tm[1].split(/\s*[|;,]\s*/).filter(Boolean).forEach(x=>{ if(!(P.tools=P.tools||[]).includes(x)) P.tools.push(x); });
  }
  if(!(P.languages&&P.languages.length)){
    const lm=(rt||"").match(/languages?\s*(?:known)?\s*[:\-]\s*([^\n]+)/i);
    if(lm) lm[1].split(/\s*[,;|]\s*/).filter(Boolean).filter(x=>x.length<25).forEach(x=>{ if(!(P.languages=P.languages||[]).includes(x)) P.languages.push(x); });
  }
  return P;
}

'''
anchor_fn = 'function clientTailorResume(j) {'
assert patch.count(anchor_fn) == 1, f"clientTailorResume fn anchor count = {patch.count(anchor_fn)}"
patch = patch.replace(anchor_fn, ENHANCE + anchor_fn, 1)

# mod 3: recognize "EXECUTIVE SUMMARY" (and "EXECUTIVE PROFILE") as summary headings
anchor_sum = r'summary: /^(professional\s+)?(summary|objective|profile|career\s+(objective|profile))\s*[:\-]?$/i,'
new_sum = r'summary: /^(professional\s+)?(executive\s+)?(summary|profile|objective|career\s+(objective|profile))\s*[:\-]?$/i,'
assert patch.count(anchor_sum) == 1, f"H.summary anchor count = {patch.count(anchor_sum)}"
patch = patch.replace(anchor_sum, new_sum, 1)

ART.write_text(patch, encoding="utf-8")
print(f"saved modified sections patch -> {ART} ({len(patch)} bytes)")

# inject before init() (idempotent via sentinel)
SENT_START = "// === RESUME SECTIONS PATCH (v15) ==="
SENT_END = "// === END RESUME SECTIONS PATCH (v15) ==="
py = BUILDER.read_text(encoding="utf-8")

marker = "init();\n</script>"
assert py.count(marker) == 1, f"init marker count = {py.count(marker)}"

if SENT_START in py:
    py = re.sub(re.escape(SENT_START) + r".*?" + re.escape(SENT_END) + r"\n*", "", py, flags=re.S)
    print("removed previous sections-patch injection (re-running)")

block = SENT_START + "\n" + patch + "\n" + SENT_END
py = py.replace(marker, block + "\n\ninit();\n</script>", 1)
BUILDER.write_text(py, encoding="utf-8")
print(f"injected sections patch into {BUILDER}")
print("done.")
