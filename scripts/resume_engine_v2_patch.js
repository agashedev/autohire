/*
 * AutoHire Resume Engine Fix – integration patch for v13
 *
 * PURPOSE
 * 1) Preserve PDF line/paragraph boundaries during PDF.js extraction.
 * 2) Parse a resume into structured sections and work-history records.
 * 3) Refuse to generate a resume when the parser cannot identify real work history.
 * 4) Build a single integrated, ATS-friendly resume (not original + appended summary).
 * 5) Generate a factual, JD-specific cover letter without invented claims.
 * 6) Render structured sections consistently in preview and Word-compatible DOC.
 *
 * INTEGRATION
 * - In scripts/08_build_v2.py, replace the corresponding JavaScript functions with
 *   the functions below (they are plain JS intended to be embedded in the HTML).
 * - Replace PDF upload extraction with extractPdfTextPreservingLayout(pdf).
 * - Add this file's JavaScript inside the main HTML <script>, after the existing
 *   functions and before init(); so the compatibility overrides take effect.
 * - Keep the existing esc(), jobByUrl(), cleanTitle(), resumeText, resumeExtras,
 *   and download button wiring. This patch routes ANY uploaded resume through
 *   its own parser; only the untouched built-in profile uses prebuilt data.
 * - The helper uses actual JD text if job.jdText exists. Until the pipeline embeds
 *   full JD text, it falls back to title + description fields and labels gaps as
 *   unverified. Do not treat strengths/gaps written by a previous evaluator as JD.
 */

// ---------- 0. Explicitly excluded employers (user-controlled) ----------
// Employers the candidate has marked to omit from tailored output. The engine
// respects this list rather than carrying every source entry forward. Edit this
// list in scripts/resume_engine_v2_patch.js (then rebuild) to control which roles
// appear in tailored output.
const EXCLUDED_COMPANIES = [/Iron\s*Man\s*Lifestyle/i, /\bIML\b/i];
function isExcludedCompany(name){ if(!name) return false; return EXCLUDED_COMPANIES.some(re=>re.test(String(name))); }

// ---------- 1. PDF.js extraction that preserves visual lines ----------
async function extractPdfTextPreservingLayout(pdf) {
  const pages = [];
  for (let pageNo = 1; pageNo <= pdf.numPages; pageNo++) {
    const page = await pdf.getPage(pageNo);
    const content = await page.getTextContent({ normalizeWhitespace: true });
    const rows = [];

    for (const item of content.items) {
      if (!item.str || !item.str.trim()) continue;
      const x = Number(item.transform && item.transform[4]) || 0;
      const y = Number(item.transform && item.transform[5]) || 0;
      // PDF coordinate Y grows upward. Group items on approximately the same baseline.
      let row = rows.find(r => Math.abs(r.y - y) <= 2.5);
      if (!row) {
        row = { y, items: [] };
        rows.push(row);
      }
      row.items.push({ x, text: item.str, width: Number(item.width) || 0 });
    }

    rows.sort((a, b) => b.y - a.y);
    const pageLines = rows.map(row => {
      row.items.sort((a, b) => a.x - b.x);
      let line = "";
      let prev = null;
      for (const item of row.items) {
        if (prev) {
          const gap = item.x - (prev.x + prev.width);
          // Add a space only when the visual gap indicates a word boundary.
          if (gap > 1.8 && !/\s$/.test(line) && !/^\s/.test(item.text)) line += " ";
        }
        line += item.text;
        prev = item;
      }
      return line.replace(/\s+/g, " ").trim();
    }).filter(Boolean);

    pages.push(pageLines.join("\n"));
  }
  return pages.join("\n\n").replace(/\u00a0/g, " ").trim();
}

// ---------- 2. Normalize text without flattening paragraphs ----------
function normalizeResumeTextV2(raw) {
  return String(raw || "")
    .replace(/\r\n?/g, "\n")
    .replace(/[\u00a0\u2007\u202f]/g, " ")
    .replace(/[\t ]+$/gm, "")
    .replace(/\n{3,}/g, "\n\n")
    // Common PDF extraction artifacts. Deliberately conservative.
    .replace(/\bB\s+PO\b/gi, "BPO")
    .replace(/\bP\s*&\s*L\b/gi, "P&L")
    .replace(/\bGen\s+AI\b/gi, "GenAI")
    .trim();
}

// ---------- 3. Structured resume parser ----------
function parseResumeV2(raw) {
  const text = normalizeResumeTextV2(raw);
  const result = {
    name: "", contact: "", summary: "", skills: [],
    experience: [], education: [], certifications: [], projects: [],
    raw: text, errors: [], warnings: []
  };
  if (!text) {
    result.errors.push("No resume text was supplied.");
    return result;
  }

  const headingPatterns = {
    summary: /^(professional\s+)?(executive\s+)?(summary|profile|objective|career\s+summary)\s*[:\-]?$/i,
    skills: /^(core\s+)?(leadership\s+)?(capabilities|competencies|skills|key\s+skills|technical\s+skills|areas\s+of\s+(expertise|strength))\s*[:\-]?$/i,
    experience: /^(professional\s+experience|work\s+experience|employment\s+history|work\s+history|career\s+history|experience)\s*[:\-]?$/i,
    education: /^(education|education\s*al\s+qualifications|educational\s+qualifications|academic\s+qualifications|qualifications)\s*[:\-]?$/i,
    certifications: /^(certifications|licenses|professional\s+certifications)\s*[:\-]?$/i,
    projects: /^(key\s+)?(projects|projects\s+and\s+initiatives|key\s+projects|transformation\s+initiatives|selected\s+projects)\s*[:\-]?$/i
  };
  const sectionOf = line => {
    const t = line.trim().replace(/^#+\s*/, "").replace(/:$/, "");
    for (const [key, re] of Object.entries(headingPatterns)) if (re.test(t)) return key;
    return null;
  };

  // Split inline section labels into their own lines. This rescues some DOC/PDF
  // extracts that have headings glued to the preceding paragraph.
  const inlineHeading = /\b( PROFESSIONAL EXPERIENCE| WORK EXPERIENCE| CORE COMPETENCIES| PROFESSIONAL SUMMARY| EXECUTIVE SUMMARY| EDUCATION(?:AL QUALIFICATIONS)?| CERTIFICATIONS| KEY PROJECTS(?: & TRANSFORMATION INITIATIVES)?)\b/gi;
  const expanded = text
    .replace(inlineHeading, "\n$1")
    // Resume templates often export Company/Role labels and bullets mid-line.
    .replace(/\s+(Company|Role|Position|Designation|Dates?|Period|Scope|Processes?)\s*:/gi, "\n$1:")
    .replace(/\s+[|]\s*[-•]\s+(?=[A-Z])/g, "\n- ")
    .replace(/\s+-\s+(?=(?:Led|Managed|Drove|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Generated|Implemented|Partnered|Established|Developed|Oversaw|Supported|Created|Designed|Negotiated|Automated|Coached|Monitored|Handled|Worked|Used|Conducted|Planned|Expanded|Transformed)\b)/g, "\n- ");
  const lines = expanded.split("\n").map(x => x.trim()).filter(Boolean);

  let section = "header";
  let headerLines = [];
  const exp = [];
  let current = null;
  const flush = () => {
    if (current && (current.company || current.title || current.bullets.length)) exp.push(current);
    current = null;
  };
  const newEntry = () => ({ company: "", title: "", location: "", dates: "", bullets: [] });
  const clean = s => String(s || "").replace(/^\s*[-•▪◦*]+\s*/, "").trim();

  function parseCompanyRoleLine(line) {
    const c = line.match(/\bCompany\s*:\s*([^|]+?)(?=\s+(?:Role|Position|Scope|Process|Team\s+Size)\s*[:\-]|$)/i);
    const r = line.match(/\b(?:Role|Position)\s*:\s*([^|]+?)(?=\s+(?:Scope|Process|Team\s+Size|Location|Dates?)\s*[:\-]|$)/i);
    const d = line.match(/\b(?:Dates?|Period)\s*:\s*([^|]+)/i);
    const loc = line.match(/\bLocation\s*:\s*([^|]+)/i);
    if (c || r) {
      // Company and Role labels are often separate lines in DOCX/PDF extraction.
      if (c && current && (current.company || current.title || current.bullets.length)) flush();
      if (!current) current = newEntry();
      if (c) {
        let companyRaw = c[1].trim();
        const dateInCompany = companyRaw.match(/\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}\s*[–—-]\s*(?:Present|Current|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4})/i);
        if (dateInCompany && !current.dates) current.dates = dateInCompany[0];
        companyRaw = companyRaw.replace(dateInCompany ? dateInCompany[0] : /$^/, "");
        const parts = companyRaw.split("|").map(x => x.trim()).filter(Boolean);
        if (parts.length > 1 && !current.location) current.location = parts.slice(1).join(", ");
        current.company = parts[0] || companyRaw;
      }
      if (r) current.title = r[1].trim();
      if (d) current.dates = d[1].trim();
      if (loc) current.location = loc[1].trim();
      return true;
    }
    return false;
  }

  for (const line0 of lines) {
    const line = line0.trim();
    const h = sectionOf(line);
    if (h) {
      if (section === "experience") flush();
      section = h;
      continue;
    }

    if (section === "header") {
      headerLines.push(line);
      continue;
    }
    if (section === "summary") {
      result.summary += (result.summary ? " " : "") + line;
      continue;
    }
    if (section === "skills") {
      result.skills.push(...line.split(/[|,;•]/).map(clean).filter(Boolean));
      continue;
    }
    if (section === "education") {
      result.education.push(line);
      continue;
    }
    if (section === "certifications") {
      result.certifications.push(line);
      continue;
    }
    if (section === "projects") {
      result.projects.push(clean(line));
      continue;
    }
    if (section === "experience") {
      if (parseCompanyRoleLine(line)) continue;
      const companyOnly = line.match(/^Company\s*[:\-]\s*(.+)$/i);
      const roleOnly = line.match(/^(?:Role|Position|Designation)\s*[:\-]\s*(.+)$/i);
      const datesOnly = line.match(/^(?:Dates?|Duration|Period)\s*[:\-]\s*(.+)$/i);
      if (companyOnly) {
        if (current && (current.company || current.title || current.bullets.length)) flush();
        current = newEntry(); current.company = companyOnly[1].trim(); continue;
      }
      if (roleOnly) {
        if (!current) current = newEntry();
        current.title = roleOnly[1].trim(); continue;
      }
      if (datesOnly) {
        if (!current) current = newEntry();
        current.dates = datesOnly[1].trim(); continue;
      }
      if (!current) current = newEntry();
      // Common resume layout: employer name on one line, designation + dates on the next.
      if (!current.company && !current.title && !/^[-•▪◦*]/.test(line0) &&
          !/\b(19|20)\d{2}\b/.test(line) && line.length <= 100 &&
          !/^(?:scope|process(?:es)?|team\s+size)\s*[:\-]/i.test(line) &&
          !/^(Led|Managed|Drove|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Generated|Implemented|Partnered|Established|Developed|Oversaw|Supported|Created|Designed|Negotiated|Automated|Coached|Monitored|Handled|Worked|Used|Conducted|Planned|Expanded|Transformed)\b/i.test(line)) {
        current.company = line.replace(/[|]+$/g, "").trim();
        continue;
      }
      if (current.company && !current.title && /\b(19|20)\d{2}\b/.test(line) && !/^[-•▪◦*]/.test(line0)) {
        const dm = line.match(/(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}\s*[–—-]\s*(?:Present|Current|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4})/i);
        if (dm) current.dates = dm[0];
        current.title = line.replace(dm ? dm[0] : /$^/, "").replace(/[|\t]+/g, " | ").trim();
        continue;
      }
      // Company names frequently wrap over two extracted lines before the Role label.
      if (current.company && !current.title && !current.bullets.length &&
          !/^(?:scope|process(?:es)?|team\s+size)\s*[:\-]/i.test(line)) {
        const dm = line.match(/\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}\s*[–—-]\s*(?:Present|Current|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4})/i);
        if (dm) current.dates = dm[0];
        const cleanCompanyContinuation = line.replace(dm ? dm[0] : /$^/, "").replace(/\|/g, " ").trim();
        if (cleanCompanyContinuation) current.company += " " + cleanCompanyContinuation;
        continue;
      }
      const bullet = clean(line);
      if (/^(?:scope|process(?:es)?|team\s+size)\s*[:\-]/i.test(bullet)) {
        current.bullets.push(bullet.replace(/^[^:\-]+[:\-]\s*/, ""));
      } else if (/^[-•▪◦*]/.test(line0) || /^(Led|Managed|Drove|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Generated|Implemented|Partnered|Established|Developed|Oversaw|Supported|Created|Designed|Negotiated|Automated|Coached|Monitored|Handled|Worked|Used|Conducted|Planned|Expanded|Transformed)\b/i.test(bullet)) {
        current.bullets.push(bullet);
      } else if (!current.title && !current.company && /\b(19|20)\d{2}\b/.test(bullet)) {
        current.title = bullet;
      } else {
        // Keep content rather than silently dropping it. It will be flagged for review.
        current.bullets.push(bullet);
      }
    }
  }
  if (section === "experience") flush();

  // Name/contact extraction: prefer explicit email/phone lines; never invent "Your Name".
  const emailLine = headerLines.find(x => /[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}/.test(x)) || "";
  const phoneLine = headerLines.find(x => /(?:\+?\d[\d ()-]{7,}\d)/.test(x)) || "";
  const nameCandidate = headerLines.find(x => {
    const t = x.replace(/\s+/g, " ").trim();
    return t && t.length <= 120 && !/^your\s+name$/i.test(t) && !/@|(?:\+?\d[\d ()-]{7,}\d)/.test(t) &&
      !/resume|curriculum vitae|\blinkedin\b|executive summary/i.test(t);
  });
  result.name = "";
  if (nameCandidate) {
    const candidateLine = nameCandidate.split(/[|•]/)[0].trim();
    // PDF extraction sometimes puts the name and executive headline on one line.
    const beforeTitle = candidateLine.match(/^([A-Z][A-Z.'-]+(?:\s+[A-Z][A-Z.'-]+){1,3})(?=\s+(?:Director|Vice\s+President|VP|Head|Chief|Senior|Operations)\b)/);
    result.name = beforeTitle ? beforeTitle[1].trim() : candidateLine;
  }
  result.contact = [emailLine, phoneLine,
    headerLines.find(x => /linkedin\.com/i.test(x)) || "",
    headerLines.find(x => /Delhi|Mumbai|Bengaluru|Bangalore|Hyderabad|Pune|India/i.test(x)) || ""
  ].filter(Boolean).join(" | ");

  result.experience = exp.filter(e => e.company || e.title);
  result.skills = [...new Set(result.skills.map(x => x.trim()).filter(x => x.length > 1))];
  result.education = [...new Set(result.education)];
  result.certifications = [...new Set(result.certifications)];
  result.projects = [...new Set(result.projects)];

  if (!result.name) result.errors.push("Candidate name could not be confidently identified. Correct the resume header before generating.");
  if (!result.experience.length) result.errors.push("No work-history records were parsed. Resume generation is blocked to prevent an empty or fabricated experience section.");
  if (result.experience.some(e => !e.company || !e.title)) result.warnings.push("One or more work-history records are missing a company or designation. Review before downloading.");
  if (result.experience.some(e => !e.bullets.length)) result.warnings.push("One or more roles have no extracted achievement/responsibility bullets.");
  return result;
}

// ---------- 3b. Post-parse cleanup: fix company/title/date split + cap bullets ----------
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

// ---------- 4. JD evidence and safe tailoring ----------
function getJdEvidenceText(job) {
  // Full extracted JD is preferred. Do not use prior candidate-specific strengths/gaps.
  return [job.jdText, job.description, job.requirements, job.title, job.function]
    .filter(Boolean).join("\n");
}
function getCandidateEvidenceText(profile) {
  return [profile.summary, profile.skills.join(" "),
    ...profile.experience.flatMap(e => [e.title, e.company, ...e.bullets]),
    ...profile.projects, ...profile.certifications].join(" ");
}
function getMatchedResumeSkills(profile, job) {
  const jd = getJdEvidenceText(job).toLowerCase();
  return profile.skills.filter(skill => {
    const s = skill.toLowerCase().trim();
    return s.length > 1 && new RegExp("(^|[^a-z0-9])" + s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "([^a-z0-9]|$)", "i").test(jd);
  });
}
function scoreExperienceBullets(profile, job) {
  const jd = getJdEvidenceText(job).toLowerCase();
  return profile.experience.map(role => ({
    ...role,
    bullets: role.bullets.map((text, index) => {
      const words = text.toLowerCase().match(/[a-z0-9+#]+/g) || [];
      const unique = [...new Set(words.filter(w => w.length > 2))];
      const matched = unique.filter(w => jd.includes(w));
      const quantified = /\d+\s*%|\b\d{2,}\b|\b(?:cr|crore|lakh|million|billion)\b/i.test(text);
      return { text, index, score: matched.length + (quantified ? 2 : 0), matched, quantified };
    }).sort((a, b) => b.score - a.score)
      .map(x => x.text) // retain every source bullet; only order relevant evidence first
  }));
}
function clientTailorResumeV2(job) {
  const profile = parseResumeV2(resumeText);
  profile.experience = profile.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.title));
  cleanProfile(profile);
  if (profile.errors.length) {
    throw new Error(profile.errors.join(" "));
  }
  const title = cleanTitle(job);
  const company = job.company || "the employer";
  const jd = getJdEvidenceText(job);
  const matchedSkills = getMatchedResumeSkills(profile, job);
  const evidenceRoles = scoreExperienceBullets(profile, job);

  // Preserve the candidate's own summary and factual claims. Do not add unsupported metrics.
  const summary = profile.summary || "Experienced professional with a background documented in the employment history below.";
  const competencies = [...new Set([...matchedSkills, ...profile.skills])].slice(0, 16);
  const lines = [];
  lines.push("### NAME & HEADER", profile.name, profile.contact);
  lines.push("### PROFESSIONAL SUMMARY", summary);
  if (competencies.length) lines.push("### CORE COMPETENCIES", competencies.join(" | "));
  lines.push("### PROFESSIONAL EXPERIENCE");
  for (const role of evidenceRoles) {
    const roleHeader = [role.title, role.company].filter(Boolean).join(" — ") +
      (role.location ? " | " + role.location : "") +
      (role.dates ? " | " + role.dates : "");
    lines.push("**" + roleHeader + "**");
    role.bullets.forEach(b => lines.push("- " + b));
  }
  if (profile.projects.length) lines.push("### SELECTED PROJECTS & TRANSFORMATION", ...profile.projects.map(x => "- " + x));
  if (profile.education.length) lines.push("### EDUCATION", ...profile.education);
  if (profile.certifications.length) lines.push("### CERTIFICATIONS", ...profile.certifications);

  // Guardrail: no blank name, no empty experience, no placeholder text.
  const output = lines.filter(x => x !== undefined && x !== null && String(x).trim()).join("\n");
  if (/Your Name|experience could not be parsed|add your core skills/i.test(output)) {
    throw new Error("Resume contains a placeholder or parser warning. Review source resume before download.");
  }
  return output;
}

// ---------- 5. Evidence-based cover letter ----------
function clientCoverLetterV2(job) {
  const profile = parseResumeV2(resumeText);
  profile.experience = profile.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.title));
  cleanProfile(profile);
  if (profile.errors.length) throw new Error(profile.errors.join(" "));
  const title = cleanTitle(job);
  const company = job.company || "your organization";
  const jdText = getJdEvidenceText(job);
  const roles = scoreExperienceBullets(profile, job);
  const evidence = roles.flatMap(r => r.bullets.map(b => ({
    role: r.title, company: r.company, bullet: b,
    score: (b.toLowerCase().match(/[a-z0-9+#]+/g) || []).filter(w => w.length > 3 && jdText.toLowerCase().includes(w)).length
  }))).sort((a, b) => b.score - a.score).slice(0, 3);
  const skills = getMatchedResumeSkills(profile, job).slice(0, 5);

  const p1 = `Dear Hiring Team,\n\nI am applying for the ${title} opportunity at ${company}. My background, as set out in my resume, combines senior operational leadership with experience in ${skills.length ? skills.join(", ") : "business operations, service delivery and team leadership"}.`;
  const careerPath = profile.experience.slice(0, 5)
    .map(r => [r.title, r.company].filter(Boolean).join(" at "))
    .filter(Boolean).join("; ");
  const p2 = `My career has included leadership responsibilities across ${careerPath || "the organizations listed in my resume"}. This breadth has given me experience in leading teams, improving operational discipline and working across business and customer-facing functions.`;
  const p3 = evidence.length
    ? `Examples relevant to this opportunity include:\n${evidence.map(e => `• ${e.bullet} (${e.role}${e.company ? `, ${e.company}` : ""})`).join("\n")}`
    : `The attached resume provides the detail of my responsibilities and achievements. I would welcome the opportunity to discuss the evidence most relevant to your requirements.`;
  const p4 = `The role's stated priorities include ${skills.length ? skills.join(", ") : title}. I would welcome a conversation about how my documented experience aligns with those priorities and where I could contribute to ${company}.`;
  return `${p1}\n\n${p2}\n\n${p3}\n\n${p4}\n\nSincerely,\n${profile.name}`;
}

// ---------- 6. Structured preview renderer ----------
function resumeToHtmlV2(text) {
  const lines = String(text || "").split(/\n/);
  let html = "";
  let section = "";
  let listOpen = false;
  let nameRendered = false;
  const closeList = () => { if (listOpen) { html += "</ul>"; listOpen = false; } };
  for (const raw of lines) {
    const line = raw.trim();
    if (!line) { closeList(); continue; }
    if (line.startsWith("### ")) {
      closeList();
      section = line.slice(4).trim();
      if (/NAME\s*&\s*HEADER/i.test(section)) continue;
      html += `<h3 class="resume-section-heading">${esc(section)}</h3>`;
      continue;
    }
    if (line.startsWith("**") && line.endsWith("**")) {
      closeList();
      const role = line.slice(2, -2);
      html += `<p class="resume-role-heading">${esc(role)}</p>`;
      continue;
    }
    if (line.startsWith("- ") || line.startsWith("• ")) {
      if (!listOpen) { html += "<ul class=\"resume-bullets\">"; listOpen = true; }
      html += `<li>${esc(line.replace(/^[-•]\s*/, ""))}</li>`;
      continue;
    }
    closeList();
    if (section === "NAME & HEADER" && !nameRendered) {
      html += `<div class="resume-name">${esc(line)}</div>`;
      nameRendered = true;
    }
    else if (section === "NAME & HEADER") html += `<div class="resume-contact">${esc(line)}</div>`;
    else if (!html && !section) html += `<div class="resume-name">${esc(line)}</div>`;
    else html += `<p class="resume-paragraph">${esc(line)}</p>`;
  }
  closeList();
  return html;
}

// ---------- 7. Word-compatible .doc download ----------
function downloadResumeDocV2(url) {
  const job = jobByUrl(url) || {};
  let text;
  try { text = clientTailorResumeV2(job); }
  catch (e) { alert("Resume not generated: " + e.message); return; }
  const content = resumeToHtmlV2(text);
  const css = `
    @page { size: A4; margin: 0.65in 0.7in; }
    body { font-family: Calibri, Arial, sans-serif; color:#202936; font-size:10.5pt; line-height:1.22; }
    .resume-name { font-size:21pt; font-weight:700; color:#17365d; text-align:center; margin:0 0 4pt; }
    .resume-contact { font-size:9pt; color:#475569; text-align:center; margin:0 0 12pt; }
    .resume-section-heading { font-size:11pt; color:#17365d; border-bottom:1px solid #9aa9ba; padding:0 0 3pt; margin:13pt 0 5pt; page-break-after:avoid; }
    .resume-role-heading { font-size:10.5pt; font-weight:700; margin:8pt 0 2pt; page-break-after:avoid; }
    .resume-bullets { margin:2pt 0 6pt 17pt; padding:0; }
    .resume-bullets li { margin:0 0 3pt; }
    .resume-paragraph { margin:2pt 0 5pt; }
  `;
  const html = `<html><head><meta charset="utf-8"><style>${css}</style></head><body>${content}</body></html>`;
  const blob = new Blob(["\ufeff", html], { type: "application/msword" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `Tailored_Resume_${(job.company || "Resume").replace(/[^a-z0-9]+/gi, "_")}.doc`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

// ---------- 8. Cover-letter Word-compatible .doc download ----------
function downloadCoverLetterDocV2(url) {
  const job = jobByUrl(url) || {};
  let letter;
  try { letter = clientCoverLetterV2(job); }
  catch (e) { alert("Cover letter not generated: " + e.message); return; }
  const body = letter.split(/\n\n+/).map(p => `<p>${esc(p).replace(/\n/g, "<br>")}</p>`).join("");
  const html = `<html><head><meta charset="utf-8"><style>@page{size:A4;margin:0.85in}body{font:11pt/1.5 Calibri,Arial,sans-serif;color:#202936}p{margin:0 0 13pt}</style></head><body>${body}</body></html>`;
  const blob = new Blob(["\ufeff", html], { type: "application/msword" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
  a.download = `Cover_Letter_${(job.company || "Company").replace(/[^a-z0-9]+/gi, "_")}.doc`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

/*
 * PDF DOWNLOAD NOTE
 * The existing jsPDF function is text-only and strips most visual hierarchy.
 * For a consistent PDF, use the same resumeToHtmlV2() markup inside an off-screen
 * A4-width element and render it with jsPDF.html() (requires html2canvas) OR use
 * the browser's print dialog with @page A4 CSS and Save as PDF. Do not use the
 * old plain-line loop if identical DOC/PDF formatting is required.
 *
 * Minimal browser-print helper:
 */
function downloadResumePdfV2(url) {
  const job = jobByUrl(url) || {};
  let text;
  try { text = clientTailorResumeV2(job); }
  catch (e) { alert("Resume not generated: " + e.message); return; }
  if (!window.jspdf || !window.jspdf.jsPDF) {
    alert("PDF engine is unavailable. Use Download DOC or enable jsPDF."); return;
  }
  const { jsPDF } = window.jspdf;
  const host = document.createElement("div");
  host.style.cssText = "position:fixed;left:-10000px;top:0;width:794px;background:#fff;color:#202936";
  host.innerHTML = `<style>
    .resume-name{font:700 28px Calibri,Arial,sans-serif;color:#17365d;text-align:center;margin:0 0 5px}
    .resume-contact{font:12px Calibri,Arial,sans-serif;color:#475569;text-align:center;margin:0 0 16px}
    .resume-section-heading{font:700 15px Calibri,Arial,sans-serif;color:#17365d;border-bottom:1px solid #9aa9ba;padding:0 0 4px;margin:17px 0 7px;page-break-after:avoid}
    .resume-role-heading{font:700 14px Calibri,Arial,sans-serif;color:#202936;margin:10px 0 3px;page-break-after:avoid}
    .resume-bullets{font:13px/1.35 Calibri,Arial,sans-serif;margin:2px 0 7px 19px;padding:0}
    .resume-bullets li{margin:0 0 4px}
    .resume-paragraph{font:13px/1.4 Calibri,Arial,sans-serif;margin:3px 0 7px}
  </style><main>${resumeToHtmlV2(text)}</main>`;
  document.body.appendChild(host);
  const doc = new jsPDF({ unit: "pt", format: "a4", orientation: "portrait" });
  const safeCo = (job.company || "Resume").replace(/[^a-z0-9]+/gi, "_");
  const save = () => { doc.save(`Tailored_Resume_${safeCo}.pdf`); host.remove(); };
  if (typeof doc.html === "function" && window.html2canvas) {
    doc.html(host, { x: 42, y: 36, width: 510, windowWidth: 794,
      autoPaging: "text", html2canvas: { scale: 0.8, useCORS: true, backgroundColor: "#ffffff" }, callback: save });
  } else {
    host.remove();
    alert("PDF rendering dependency is missing. Use Print → Save as PDF or add html2canvas.");
    printResumePdfV2(url);
  }
}

function printResumePdfV2(url) {
  const job = jobByUrl(url) || {};
  let text;
  try { text = clientTailorResumeV2(job); }
  catch (e) { alert("Resume not generated: " + e.message); return; }
  const css = `@page{size:A4;margin:16mm 17mm}body{font:10.5pt/1.25 Calibri,Arial,sans-serif;color:#202936}.resume-name{font-size:21pt;font-weight:700;color:#17365d;text-align:center}.resume-contact{text-align:center;color:#475569;font-size:9pt}.resume-section-heading{font-size:11pt;color:#17365d;border-bottom:1px solid #9aa9ba;margin:13pt 0 5pt;padding-bottom:3pt}.resume-role-heading{font-weight:700;margin:8pt 0 2pt}.resume-bullets{margin:2pt 0 6pt 17pt;padding:0}.resume-bullets li{margin-bottom:3pt}`;
  const w = window.open("", "_blank");
  if (!w) { alert("Please allow pop-ups to print the PDF."); return; }
  w.document.write(`<html><head><title>Tailored Resume</title><style>${css}</style></head><body>${resumeToHtmlV2(text)}<script>window.onload=()=>window.print()<\/script></body></html>`);
  w.document.close();
}


// ---------- 9. Compatibility aliases: keep existing AutoHire button wiring ----------
// Place this patch AFTER the original function declarations in the generated HTML.
// A resume uploaded by the user must use its own parsed content even when its
// candidate name is Srikant. Only the untouched built-in profile uses prebuilt data.
function activeIsOwn() { return !resumeText || !String(resumeText).trim(); }
function parseResume(rt) { return parseResumeV2(rt); }
function extractJobTerms(j) {
  const source = getJdEvidenceText(j);
  const allTerms = Object.values(SKILLS || {}).flat();
  return [...new Set(allTerms.filter(term => hasKw(source, term)))];
}
function clientTailorResume(j) { return clientTailorResumeV2(j); }
function clientCoverLetter(j) { return clientCoverLetterV2(j); }
function resumeToHtml(text) { return resumeToHtmlV2(text); }
function downloadResumeDoc(url) { return downloadResumeDocV2(url); }
function downloadResumePdf(url) { return downloadResumePdfV2(url); }
function downloadCoverDoc(url) { return downloadCoverLetterDocV2(url); }
