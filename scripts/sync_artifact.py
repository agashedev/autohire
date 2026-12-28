#!/usr/bin/env python3
# Syncs the cleanProfile post-processor (added directly to 08_build_v2.py) into the
# V2 patch artifact scripts/resume_engine_v2_patch.js, so the artifact stays a
# faithful recoverable reference of what's embedded in the built HTML.
import pathlib

ART = pathlib.Path(__file__).resolve().parent / 'resume_engine_v2_patch.js'
s = ART.read_text(encoding='utf-8')

CLEAN = r'''// ---------- 3b. Post-parse cleanup: fix company/title/date split + cap bullets ----------
// PDF extraction often splits a role's date range across lines or glues the role
// line onto the company. This re-splits each role cleanly: pull any date range
// out of the company/title blob into dates, split company vs title at the first
// senior role keyword, and cap bullets per role so the resume stays ~2-3 pages.
const BULLETS_PER_ROLE = 5;
function cleanProfile(profile){
  const ROLE_KW=/\b(Vice\s+President|VP|Business\s+Head|General\s+Manager|Assistant\s+Manager|Senior\s+Manager|Team\s+Leader|Director|Head|Manager|Principal|Lead|Specialist|Analyst|Consultant|Executive|Founder|CEO|COO|CTO|CFO)\b/i;
  const DRX=/((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}|(?:19|20)\d{2})\s*[–—-]\s*(Present|Current|Till\s+Date|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}|(?:19|20)\d{2})/i;
  profile.experience=profile.experience.map(role=>{
    let company=(role.company||"").trim(), title=(role.title||"").trim();
    let dates=(role.dates||"").trim(), location=(role.location||"").trim();
    let blob=[company,title].filter(Boolean).join(" ");
    const dm=blob.match(DRX);
    if(dm){ if(!dates)dates=dm[0]; blob=blob.replace(dm[0]," ").replace(/\s+/g," ").trim(); }
    const km=blob.match(ROLE_KW);
    if(km){
      let tPart=blob.slice(km.index).trim();
      let cPart=blob.slice(0,km.index).replace(/[|•–—\s]+$/,"").trim();
      if(tPart.includes("|")){const[i,...r]=tPart.split("|");tPart=i.trim();if(!location)location=r.join("|").trim();}
      else{const m2=tPart.split(/\s{2,}/); if(m2.length>1){tPart=m2[0].trim(); if(!location)location=m2.slice(1).join(" ").trim();}}
      if(cPart.includes("|")){const[i,...r]=cPart.split("|");cPart=i.trim();if(!location)location=r.join("|").trim();}
      if(cPart)company=cPart;
      if(tPart)title=tPart;
    }else{
      company=blob.split("|")[0].trim();
    }
    return {company,title,location,dates,bullets:(role.bullets||[]).slice(0,BULLETS_PER_ROLE)};
  });
  return profile;
}

'''

anchor4 = '// ---------- 4. JD evidence and safe tailoring ----------'
assert s.count(anchor4) == 1, "section-4 anchor not unique in artifact"
if 'function cleanProfile(' not in s:
    s = s.replace(anchor4, CLEAN + anchor4, 1)

excl = '  profile.experience = profile.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.title));'
if s.count(excl) == 2 and '  cleanProfile(profile);' not in s:
    s = s.replace(excl, excl + '\n  cleanProfile(profile);')

ART.write_text(s, encoding='utf-8')
print(f"synced cleanProfile into {ART} ({len(s)} bytes)")
print('cleanProfile present:', 'function cleanProfile(' in s)
print('cleanProfile calls:', s.count('cleanProfile(profile);'))
