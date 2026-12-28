/*
AutoHire v13 — Resume Sections & Content Preservation Patch
Replace the existing parseResume(rt) and clientTailorResume(j) functions
in scripts/08_build_v2.py's embedded JavaScript with the versions below.

Dependencies retained from AutoHire:
  hasKw(), extractJobTerms(), cleanTitle(), resumeText, esc()
This patch does not generate facts. It preserves source content and classifies it.
*/


function detectResumeName(text) {
  if (!text) return "";
  const lines = text.replace(/\r\n?/g, "\n").split("\n").map(x => x.trim()).filter(Boolean);
  const skip = /^(resume|curriculum vitae|cv|objective|summary|professional summary|profile|work experience|professional experience|education|skills)$/i;
  for (const line of lines.slice(0, 14)) {
    if (skip.test(line) || line.length > 55 || /@|https?:\/\/|\d{4,}/.test(line)) continue;
    if (/\b(address|mobile|phone|email|linkedin|contact)\b/i.test(line)) continue;
    if (/^[A-Z][A-Za-z.'’-]+(?:\s+[A-Z][A-Za-z.'’-]+){1,4}$/.test(line)) return line;
  }
  return "";
}

function parseResume(rt) {
  const out = {
    name: "", contact: "", summary: "", skills: [], tools: [],
    experience: [], education: [], certifications: [], projects: [],
    achievements: [], languages: [], additional: [], raw: rt || "",
    warnings: []
  };
  if (!rt) return out;

  const normalize = s => (s || "")
    .replace(/\u00a0/g, " ")
    .replace(/[ \t]+/g, " ")
    .replace(/^\s*[•▪◦●‣\uf0b7]\s*/, "- ")
    .trim();

  const lines = rt.replace(/\r\n?/g, "\n").split("\n")
    .map(normalize).filter(Boolean);

  const H = {
    summary: /^(professional\s+)?(executive\s+)?(summary|profile|objective|career\s+(objective|profile))\s*[:\-]?$/i,
    skills: /^(skills|core\s+(competencies|skills)|technical\s+skills|key\s+skills|areas\s+of\s+(expertise|strength)|competencies)$/i,
    experience: /^(work\s+experience|professional\s+experience|experience|employment(\s+history)?|work\s+history|career\s+history)$/i,
    educationCombined: /^education\s*(and|&)\s*certifications?$/i,
    education: /^(education|academic\s+(background|qualifications)|qualifications|educational\s+background)$/i,
    certifications: /^(certifications?|certifications?\s*(and|&)\s*professional\s+development|licenses?\s*(and|&)\s*certifications?|professional\s+development|training\s*(and|&)\s*certifications?)$/i,
    projects: /^(projects?|key\s+projects?|selected\s+projects?|projects?\s*(and|&)\s*(initiatives|achievements)|selected\s+.*initiatives|.*transformation\s+initiatives)$/i,
    achievements: /^(initiatives(\s+taken)?(\s*(and|&)\s*achievements?)?|achievements?|awards?\s*(and|&)\s*recognition|key\s+achievements?)$/i,
    languages: /^(languages?|languages?\s+known)$/i,
    tools: /^(systems?\s+(worked|used)|tools?\s+(worked|used)|technology\s+stack|technology\s*(and|&)\s*analytical\s*capabilities|technical\s+tools|software\s+and\s+tools)$/i,
    personal: /^(personal\s+details?|personal\s+information|hobbies|interests)$/i
  };

  function headingOf(t) {
    for (const k of Object.keys(H)) if (H[k].test(t)) return k;
    return null;
  }

  function cleanBullet(t) {
    return normalize(t).replace(/^[-*]\s*/, "")
      .replace(/^\d+[\.)]\s*/, "").trim();
  }

  function pushUnique(arr, value) {
    const v = (value || "").trim();
    if (!v) return;
    if (!arr.some(x => x.toLowerCase() === v.toLowerCase())) arr.push(v);
  }

  function appendWrapped(arr, value) {
    const v = (value || "").trim();
    if (!v) return;
    const last = arr[arr.length - 1];
    const isDateOnly = /^(?:\(?\s*(?:19|20)\d{2}\s*[-–]\s*(?:19|20)\d{2}\s*\)?|\(?\s*(?:19|20)\d{2}\s*\)?)$/.test(v);
    if (last && (isDateOnly || /(?:\b(?:a|an|the|with|for|of|to|and|less|from|across|in|by|on|through|via))$/i.test(last) ||
        /^[a-z0-9]/.test(v) && !/^[A-Z][A-Za-z .&/-]{2,40}$/.test(v))) {
      arr[arr.length - 1] = last + " " + v;
    } else {
      pushUnique(arr, v);
    }
  }

  // Split combined "Education and Certifications" content using credential evidence.
  function credentialType(line) {
    const s = line.toLowerCase();
    const cert = /\b(six sigma|lean six sigma|yellow belt|green belt|black belt|pmp|prince2|scrum|certified|certification|license|licence|workshop|mastermind|training|development programme|development program)\b/i;
    const degree = /\b(mba|pgdm|pgdbm|b\.?\s?sc|bachelor|master|b\.?\s?com|b\.?\s?a|m\.?\s?sc|m\.?\s?com|ph\.?d|diploma|graduation|post.?graduate|university|college|institute)\b/i;
    if (cert.test(s)) return "certification";
    if (degree.test(s)) return "education";
    return "education"; // preserve ambiguous credentials under Education, never invent a certification
  }

  // Find candidate name/contact from the document header.
  const firstHeadingIdx = lines.findIndex(x => headingOf(x));
  const header = lines.slice(0, Math.min(12, lines.length));
  const contactLines = [];
  for (const line of header) {
    if (/@|\+?\d[\d\s().-]{7,}/.test(line) ||
        /\b(address|mobile|phone|email|tel|linkedin|contact)\b/i.test(line)) {
      contactLines.push(line);
      continue;
    }
    if (!out.name && line.split(/\s+/).length <= 5 &&
        !/^(resume|curriculum vitae|cv|objective|professional summary|summary|profile)$/i.test(line) &&
        !/^(skills|education|work experience|professional experience)$/i.test(line) &&
        /^[A-Z][A-Za-z.'’-]+(?:\s+[A-Z][A-Za-z.'’-]+){1,4}$/.test(line)) {
      out.name = line.replace(/[|•]+$/g, "").trim();
    }
  }
  out.contact = contactLines.join(" | ");

  let section = null;
  let entry = null;
  let pendingCompany = "";
  let pendingDate = "";

  const flushEntry = () => {
    if (entry && (entry.company || entry.position || entry.bullets.length)) {
      entry.bullets = entry.bullets.filter(Boolean);
      out.experience.push(entry);
    }
    entry = null;
  };

  const dateLine = s => {
    const v = (s || "").trim();
    if (v.length > 85) return false;
    return /\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[’']?\s*\d{2,4}\b/i.test(v) ||
      /\b(?:19|20)\d{2}\s*[-–]\s*(?:(?:19|20)\d{2}|present|current)\b/i.test(v) ||
      /\b(?:till|to)\s+date\b/i.test(v) ||
      /^\s*(?:present|current)\s*$/i.test(v);
  };

  const isCompanyLabel = s => /^company\s*[:\-]/i.test(s);
  const isPositionLabel = s => /^(position|designation|role|title)\s*[:\-]/i.test(s);

  const isLikelyCompanyLine = s =>
    s.length > 3 && s.length < 120 &&
    !dateLine(s) && !/^[-*]/.test(s) &&
    !/^(projects?|responsibilities|scope|location)\s*[:\-]/i.test(s);

  for (let lineIndex = 0; lineIndex < lines.length; lineIndex++) {
    const t = normalize(lines[lineIndex]);
    const h = headingOf(t);
    if (h) {
      flushEntry();
      section = h;
      continue;
    }

    // Explicit company labels always begin an employment entry, even when a source
    // resume places achievements before a later role or uses a non-standard order.
    if (isCompanyLabel(t)) {
      flushEntry();
      section = "experience";
      entry = { company: t.replace(/^company\s*[:\-]\s*/i, "").trim(), position: "", dates: "", bullets: [] };
      continue;
    }

    // Section content
    if (section === "summary") {
      out.summary += (out.summary ? " " : "") + cleanBullet(t);
      continue;
    }

    if (section === "skills") {
      const v = cleanBullet(t);
      const systemMatch = v.match(/^(systems?|tools?)\s+(worked|used)\s*[:\-]\s*(.*)$/i);
      if (systemMatch) {
        systemMatch[3].split(/\s*[|;,]\s*/).filter(Boolean)
          .forEach(x => pushUnique(out.tools, x));
      } else {
        // Skills are commonly separated by pipes, commas or semicolons.
        v.split(/\s*[|;,]\s*/).filter(Boolean).forEach(x => pushUnique(out.skills, x));
      }
      continue;
    }

    if (section === "tools") {
      const v = t.replace(/^(systems?|tools?)\s+(worked|used)\s*[:\-]\s*/i, "");
      v.split(/\s*[|;,]\s*/).filter(Boolean).forEach(x => pushUnique(out.tools, x));
      continue;
    }

    if (section === "education" || section === "educationCombined" ||
        section === "certifications") {
      const v = cleanBullet(t);
      if (section === "certifications") {
        appendWrapped(out.certifications, v);
      } else if (section === "educationCombined") {
        if (credentialType(v) === "certification") appendWrapped(out.certifications, v);
        else appendWrapped(out.education, v);
      } else {
        appendWrapped(out.education, v);
      }
      continue;
    }

    if (section === "projects") {
      const project = cleanBullet(t);
      if (project) appendWrapped(out.projects, project);
      continue;
    }

    if (section === "achievements") {
      const achievement = cleanBullet(t);
      if (achievement) appendWrapped(out.achievements, achievement);
      continue;
    }

    if (section === "languages") {
      cleanBullet(t).split(/\s*[,;|]\s*/).filter(Boolean)
        .forEach(x => pushUnique(out.languages, x));
      continue;
    }

    if (section === "personal") {
      // Deliberately do not include DOB, gender, marital status or family details.
      if (/^(date of birth|dob|father'?s name|mother'?s name|gender|marital status|nationality)\s*:/i.test(t)) continue;
      if (/^(hobbies|interests)\s*$/i.test(t)) continue;
      pushUnique(out.additional, cleanBullet(t));
      continue;
    }

    if (section === "experience") {
      if (isPositionLabel(t)) {
        if (!entry) entry = { company: pendingCompany, position: "", dates: "", bullets: [] };
        let value = t.replace(/^(position|designation|role|title)\s*[:\-]\s*/i, "");
        const dm = value.match(/[([]([^()[\]]{3,45})[)\]]/);
        if (dm) {
          entry.dates = dm[1].trim();
          value = value.replace(dm[0], "").trim();
        }
        entry.position = value;
        continue;
      }

      const bullet = /^[-*]\s*/.test(t);
      const value = cleanBullet(t);

      if (!entry) entry = { company: pendingCompany, position: "", dates: "", bullets: [] };

      // Generic layouts: company line, date line, designation line, then bullets.
      const nextLine = normalize(lines[lineIndex + 1] || "");
      const nextLooksLikeDate = nextLine && dateLine(nextLine);

      // Generic layouts: company name is often followed by a separate date line.
      // A new company is detected when a completed role is followed by another
      // company-like line and then a date line.
      if (entry.company && entry.position && nextLooksLikeDate &&
          isLikelyCompanyLine(value) && !dateLine(value) &&
          !/^[-*]/.test(t) && !/\b(led|managed|responsible|handling|driving|maintaining|monitoring|conducted|developed|worked|supported)\b/i.test(value)) {
        flushEntry();
        entry = { company: value, position: "", dates: "", bullets: [] };
        pendingCompany = value;
        continue;
      }

      if (!entry.company && !entry.position && isLikelyCompanyLine(value) && !dateLine(value)) {
        pendingCompany = value;
        entry.company = value;
        continue;
      }

      if (!entry.dates && dateLine(value) && value.length < 120) {
        // Combined role/date lines such as "Director – Operations | June 2024 – Present".
        const dateMatch = value.match(/((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[’']?\s*\d{2,4}.*?(?:Present|Current|Till\s+date|To\s+date|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[’']?\s*\d{2,4})|\b(?:19|20)\d{2}\s*[-–]\s*(?:Present|Current|(?:19|20)\d{2})\b)/i);
        if (dateMatch) {
          const left = value.slice(0, dateMatch.index).replace(/[|–—-]+\s*$/, "").trim();
          if (left && !entry.position) entry.position = left;
          entry.dates = dateMatch[1].trim();
        } else {
          entry.dates = value;
        }
        pendingDate = entry.dates;
        continue;
      }

      if (!entry.position && !bullet && value.length < 130 &&
          !/^(scope|location|client)\s*[:\-]/i.test(value)) {
        entry.position = value;
        if (!entry.dates && pendingDate) entry.dates = pendingDate;
        continue;
      }

      if (/^projects?\s*[:\-]/i.test(value)) {
        let project = value.replace(/^projects?\s*[:\-]\s*/i, "");
        // Join PDF-wrapped continuation lines while the project phrase is unfinished.
        while (lineIndex + 1 < lines.length &&
          /\b(?:less|of|for|with|and|to|from|across|in|by|through|via|the|a|an)$/i.test(project)) {
          const continuation = normalize(lines[lineIndex + 1]);
          if (!continuation || headingOf(continuation) || isCompanyLabel(continuation) ||
              isPositionLabel(continuation) || /^[-*]/.test(continuation) || dateLine(continuation)) break;
          project += " " + cleanBullet(continuation);
          lineIndex++;
        }
        pushUnique(out.projects, project);
        entry.bullets.push("Project: " + project);
        continue;
      }

      if (value) {
        if (bullet) pushUnique(entry.bullets, value);
        else appendWrapped(entry.bullets, value);
      }
      continue;
    }

    // Before a recognized section or after an unknown heading, preserve no personal data
    // automatically. Avoid silently assigning unrelated lines to a resume section.
  }

  flushEntry();

  // If the source has no explicit projects heading, project labels inside experience
  // have already been captured above. Keep achievements distinct from projects.
  if (!out.name && typeof detectResumeName === "function") {
    out.name = detectResumeName(rt) || "";
  }
  if (!out.name) out.warnings.push("Candidate name could not be confidently identified.");
  if (!out.experience.length) out.warnings.push("No employment entries were confidently parsed.");
  if (!out.education.length && !out.certifications.length) {
    out.warnings.push("No education or certification entries were identified.");
  }
  return out;
}

// section post-processor: re-split education/certifications, recover inline tools + languages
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

function clientTailorResume(j) {
  const rt = resumeText || "";
  const P = parseResume(rt);
  P.experience = P.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.position));
  cleanProfile(P);
  enhanceSections(P, rt);
  const critical = P.warnings.filter(w => /name could not|No employment entries/i.test(w));
  if (critical.length) throw new Error(critical.join("; "));
  const title = cleanTitle(j);
  const company = j.company || "the company";
  const terms = extractJobTerms(j);
  const sourceText = [
    P.summary, P.skills.join(" "), P.tools.join(" "),
    P.experience.map(e => [e.position, e.company, e.bullets.join(" ")].join(" ")).join(" "),
    P.projects.join(" "), P.achievements.join(" ")
  ].join(" ");
  const hits = terms.filter(t => hasKw(sourceText, t));

  const summary = P.summary
    ? P.summary
    : "Experienced professional with a background reflected in the employment history below.";
  const competencies = [...new Set([
    ...hits,
    ...P.skills.filter(s => terms.some(t => hasKw(s, t))),
    ...P.skills
  ])].slice(0, 18);

  let output = `### NAME & HEADER\n${P.name || "Candidate Name"}`;
  if (P.contact) output += `\n${P.contact}`;

  output += `\n### PROFESSIONAL SUMMARY\n${summary}`;
  output += `\nTarget role: ${title} | ${company}.`;
  if (competencies.length) {
    output += `\n### CORE COMPETENCIES\n${competencies.join(" | ")}`;
  }

  if (P.experience.length) {
    output += "\n### PROFESSIONAL EXPERIENCE";
    for (const e of P.experience) {
      const heading = [e.position, e.company].filter(Boolean).join(" — ");
      output += `\n**${heading || "Professional Experience"}**${e.dates ? " | " + e.dates : ""}`;
      for (const bullet of e.bullets) {
        if (!/^Project:\s*/i.test(bullet)) output += `\n- ${bullet}`;
      }
    }
  } else {
    output += "\n### PROFESSIONAL EXPERIENCE\n" +
      "Employment history could not be reliably structured. Please review the source resume before downloading.";
  }

  if (P.projects.length) {
    output += "\n### SELECTED PROJECTS\n" + P.projects.map(x => "- " + x).join("\n");
  }
  if (P.achievements.length) {
    output += "\n### SELECTED ACHIEVEMENTS\n" + P.achievements.map(x => "- " + x).join("\n");
  }
  if (P.education.length) {
    output += "\n### EDUCATION\n" + P.education.map(x => "- " + x).join("\n");
  }
  if (P.certifications.length) {
    output += "\n### CERTIFICATIONS & PROFESSIONAL DEVELOPMENT\n" +
      P.certifications.map(x => "- " + x).join("\n");
  }
  if (P.tools.length) {
    output += "\n### SYSTEMS & TECHNOLOGY\n" + P.tools.join(" | ");
  }
  if (P.languages.length) {
    output += "\n### LANGUAGES\n" + P.languages.join(", ");
  }

  if (P.warnings.length) {
    output += "\n### REVIEW REQUIRED\n" + P.warnings.map(x => "- " + x).join("\n");
  }
  return output;
}
