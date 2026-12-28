#!/usr/bin/env python3
"""Robustly replace the broken CV-Help banner line (curly-quote syntax error)
in scripts/08_build_v2.py. Anchors on ASCII-only prefixes to avoid
matching curly-quote bytes."""
import re
from pathlib import Path

p = Path(__file__).resolve().parent / "08_build_v2.py"
src = p.read_text()

# 1) insert the usingNote computation right before `  let html="";` in renderCVHelp.
#    `  let html="";` may appear once here; anchor on the preceding activeName line.
anchor = 'const tailoredIsSample = !!resumeText && !/srikant/i.test(activeName);\n  let html="";\n'
assert anchor in src, "activeName anchor not found"
new_block = (
 'const tailoredIsSample = !!resumeText && !/srikant/i.test(activeName);\n'
 '  let usingNote;\n'
 '  if(tailoredIsSample){\n'
 '    usingNote="The ready-made tailored resume and cover letter below were built for Srikant -- treat them as a sample, and ask the Genie to tailor a fresh one for "+activeName+" (Genie prompt: tailor my resume for "+co+").";\n'
 '  }else{\n'
 '    usingNote="The ready-made tailored resume below matches this active profile.";\n'
 '  }\n'
 '  let html="";\n'
)
src = src.replace(anchor, new_block, 1)

# 2) replace the whole broken banner line. Match from the ASCII prefix to the
#    end of that line (the </div>`; terminator).
banner_re = re.compile(
 r'  html\+=`<div class="notice \$\{tailoredIsSample\?\'yellow\':\'blue\'\}" style="margin-bottom:12px">.*?`;\n',
 re.S
)
assert banner_re.search(src), "banner line not found"
clean_banner = (
 '  html+=`<div class="notice ${tailoredIsSample?\'yellow\':\'blue\'}" style="margin-bottom:12px">'
 '<strong>Using: ${esc(activeName)}\'s resume</strong> for the gap analysis and Genie prompts. ${esc(usingNote)}</div>`;\n'
)
src = banner_re.sub(lambda m: clean_banner, src, count=1)

p.write_text(src)
print("patched CV-Help banner (ASCII-safe)")
