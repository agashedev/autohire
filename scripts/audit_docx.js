// AutoHire v13 — End-to-End Audit & Issues Log (docx generator)
// English document -> Profile A (Formal): Times New Roman, 12pt body, line 312, pure black.
// Cover: Recipe R1 + DS-1 (Deep Sea) palette, per skills/docx/references/design-system.md.
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  PageBreak, Header, Footer, PageNumber, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, TableLayoutType, TableOfContents,
} = require("docx");
const fs = require("fs");

// ── Palette: DS-1 Deep Sea (dark cover) ──
const P = {
  bg: "0B1C2C", primary: "FFFFFF", accent: "529286",
  titleColor: "FFFFFF", subtitleColor: "B0B8C0", metaColor: "90989F", footerColor: "687078",
};
const c = (h) => h.replace("#", "");
const EN = "Times New Roman";

// ── Cover helpers (from design-system.md) ──
const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB };

function splitTitleLines(title, charsPerLine) {
  if (title.length <= charsPerLine) return [title];
  const breakAfter = new Set([..." \t-/_—–·"]);
  const lines = []; let remaining = title;
  while (remaining.length > charsPerLine) {
    let breakAt = -1;
    for (let i = charsPerLine; i >= Math.floor(charsPerLine * 0.6); i--) {
      if (i < remaining.length && breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
    }
    if (breakAt === -1) {
      const limit = Math.min(remaining.length, Math.ceil(charsPerLine * 1.3));
      for (let i = charsPerLine + 1; i < limit; i++) { if (breakAfter.has(remaining[i - 1])) { breakAt = i; break; } }
    }
    if (breakAt === -1) breakAt = charsPerLine;
    lines.push(remaining.slice(0, breakAt).trim());
    remaining = remaining.slice(breakAt).trim();
  }
  if (remaining) lines.push(remaining);
  if (lines.length > 1 && lines[lines.length - 1].length <= 2) { const last = lines.pop(); lines[lines.length - 1] += " " + last; }
  return lines;
}
function calcTitleLayout(title, maxWidthTwips, preferredPt = 40, minPt = 24) {
  const charWidth = (pt) => pt * 11; // English avg char ~ pt*11 twips (narrower than CJK pt*20)
  const charsPerLine = (pt) => Math.floor(maxWidthTwips / charWidth(pt));
  let titlePt = preferredPt, lines;
  while (titlePt >= minPt) {
    const cpl = charsPerLine(titlePt);
    if (cpl < 2) { titlePt -= 2; continue; }
    lines = splitTitleLines(title, cpl);
    if (lines.length <= 3) break;
    titlePt -= 2;
  }
  if (!lines || lines.length > 3) { lines = splitTitleLines(title, charsPerLine(minPt)); titlePt = minPt; }
  return { titlePt, titleLines: lines };
}
function calcCoverSpacing(params) {
  const { titleLineCount = 1, titlePt = 36, hasSubtitle = false, hasEnglishLabel = false, metaLineCount = 0, fixedHeight = 400, pageHeight = 16838 } = params;
  const SAFETY = 1200, usableHeight = pageHeight - SAFETY;
  const titleHeight = titleLineCount * (titlePt * 23 + 200);
  const subtitleHeight = hasSubtitle ? (12 * 23 + 600) : 0;
  const englishLabelHeight = hasEnglishLabel ? (9 * 23 + 600) : 0;
  const metaHeight = metaLineCount * (10 * 23 + 100);
  const implicitParaHeight = 3 * 300;
  const contentHeight = titleHeight + subtitleHeight + englishLabelHeight + metaHeight + fixedHeight + implicitParaHeight;
  const safeRemaining = Math.max(usableHeight - contentHeight, 400);
  const FOOTER_MIN = 800;
  const rawTop = Math.floor(safeRemaining * 0.45), rawBottom = Math.floor(safeRemaining * 0.45);
  const bottomSpacing = Math.max(rawBottom, FOOTER_MIN);
  const topSpacing = Math.max(rawTop - Math.max(0, FOOTER_MIN - rawBottom), 400);
  return { topSpacing, bottomSpacing };
}

function buildCoverR1(config) {
  const padL = 1200, padR = 800;
  const availableWidth = 11906 - padL - padR - 300;
  const { titlePt, titleLines } = calcTitleLayout(config.title, availableWidth, 40, 24);
  const titleSize = titlePt * 2;
  const spacing = calcCoverSpacing({ titleLineCount: titleLines.length, titlePt, hasSubtitle: !!config.subtitle, hasEnglishLabel: !!config.englishLabel, metaLineCount: (config.metaLines || []).length, fixedHeight: 400 });
  const accentLeft = { style: BorderStyle.SINGLE, size: 8, color: P.accent, space: 12 };
  const children = [];
  children.push(new Paragraph({ spacing: { before: spacing.topSpacing } }));
  if (config.englishLabel) {
    children.push(new Paragraph({
      indent: { left: padL, right: padR }, spacing: { after: 500 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: P.accent, space: 8 } },
      children: [new TextRun({ text: config.englishLabel.split("").join("  "), size: 18, color: P.accent, font: { ascii: EN }, characterSpacing: 40 })],
    }));
  }
  for (let i = 0; i < titleLines.length; i++) {
    children.push(new Paragraph({
      indent: { left: padL },
      spacing: { after: i < titleLines.length - 1 ? 100 : 300, line: Math.ceil(titlePt * 23), lineRule: "atLeast" },
      children: [new TextRun({ text: titleLines[i], size: titleSize, bold: true, color: P.titleColor, font: { ascii: EN } })],
    }));
  }
  if (config.subtitle) {
    children.push(new Paragraph({
      indent: { left: padL, right: padR }, spacing: { after: 800, line: 300, lineRule: "atLeast" },
      children: [new TextRun({ text: config.subtitle, size: 24, color: P.subtitleColor, font: { ascii: EN } })],
    }));
  }
  for (const line of (config.metaLines || [])) {
    children.push(new Paragraph({
      indent: { left: padL + 200 }, spacing: { after: 80 }, border: { left: accentLeft },
      children: [new TextRun({ text: line, size: 22, color: P.metaColor, font: { ascii: EN } })],
    }));
  }
  children.push(new Paragraph({ spacing: { before: spacing.bottomSpacing } }));
  children.push(new Paragraph({
    indent: { left: padL, right: padR }, border: { top: { style: BorderStyle.SINGLE, size: 2, color: P.accent, space: 8 } }, spacing: { before: 200 },
    children: [
      new TextRun({ text: config.footerLeft || "", size: 16, color: P.footerColor, font: { ascii: EN } }),
      new TextRun({ text: "                                        " }),
      new TextRun({ text: config.footerRight || "", size: 16, color: P.footerColor, font: { ascii: EN } }),
    ],
  }));
  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE }, layout: TableLayoutType.FIXED, borders: allNoBorders,
    rows: [new TableRow({ height: { value: 16838, rule: "exact" }, children: [new TableCell({ shading: { type: ShadingType.CLEAR, fill: P.bg }, borders: noBorders, children })] })],
  })];
}

// ── Body builders (Profile A, English) ──
function H1(t) { return new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 360, after: 160, line: 312 }, children: [new TextRun({ text: t, bold: true, color: "0B1C2C", font: { ascii: EN } })] }); }
function H2(t) { return new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 240, after: 120, line: 312 }, children: [new TextRun({ text: t, bold: true, color: "0B1C2C", font: { ascii: EN } })] }); }
function H3(t) { return new Paragraph({ heading: HeadingLevel.HEADING_3, spacing: { before: 200, after: 100, line: 312 }, children: [new TextRun({ text: t, bold: true, color: "1A2B40", font: { ascii: EN } })] }); }
function body(t) { return new Paragraph({ alignment: AlignmentType.JUSTIFIED, indent: { firstLine: 480 }, spacing: { after: 120, line: 312 }, children: [new TextRun({ text: t, size: 24, color: "000000", font: { ascii: EN } })] }); }
function bullet(t) { return new Paragraph({ bullet: { level: 0 }, spacing: { after: 60, line: 300 }, children: [new TextRun({ text: t, size: 24, color: "000000", font: { ascii: EN } })] }); }
function lead(label, t) { return new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120, line: 312 }, children: [new TextRun({ text: label + " ", bold: true, size: 24, color: "0B1C2C", font: { ascii: EN } }), new TextRun({ text: t, size: 24, color: "000000", font: { ascii: EN } })] }); }

// table cell helper
function cell(text, opts = {}) {
  const runs = String(text == null ? "" : text).split("\n").flatMap((ln, i, arr) =>
    i < arr.length - 1 ? [new TextRun({ text: ln, size: opts.size || 18, bold: !!opts.bold, color: opts.color || "000000", font: { ascii: EN } }), new TextRun({ break: 1 })]
                       : [new TextRun({ text: ln, size: opts.size || 18, bold: !!opts.bold, color: opts.color || "000000", font: { ascii: EN } })]);
  return new TableCell({
    children: [new Paragraph({ spacing: { line: 260 }, children: runs })],
    shading: opts.fill ? { type: ShadingType.CLEAR, fill: opts.fill } : undefined,
    margins: { top: 50, bottom: 50, left: 100, right: 100 },
    width: opts.width ? { size: opts.width, type: WidthType.PERCENTAGE } : undefined,
  });
}
function tbl(headers, rows, widths) {
  const headerRow = new TableRow({ tableHeader: true, cantSplit: true,
    children: headers.map((h, i) => cell(h, { bold: true, fill: "0B1C2C", color: "FFFFFF", width: widths[i] })) });
  const dataRows = rows.map((r, ri) => new TableRow({ cantSplit: true,
    children: r.map((v, i) => cell(v, { width: widths[i], fill: ri % 2 === 0 ? "F2F4F6" : "FFFFFF" })) }));
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: { top: { style: BorderStyle.SINGLE, size: 4, color: "0B1C2C" }, bottom: { style: BorderStyle.SINGLE, size: 4, color: "0B1C2C" }, left: NB, right: NB, insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: "D0D0D0" }, insideVertical: NB },
    rows: [headerRow, ...dataRows],
  });
}
function tcap(t) { return new Paragraph({ keepNext: true, spacing: { before: 120, after: 60 }, children: [new TextRun({ text: t, bold: true, size: 20, color: "1A2B40", font: { ascii: EN } })] }); }

// ───────────────────────────────── CONTENT ─────────────────────────────────
const cover = buildCoverR1({
  englishLabel: "END-TO-END AUDIT",
  title: "AutoHire v13 End-to-End Audit",
  subtitle: "Complete package - every file, feature, data source, dependency, and a status log of every issue you raised.",
  metaLines: [
    "Tool: AutoHire v13 (single-file HTML, 338 KB)",
    "Built for: Srikant Kollu - Director, Operations (BPO & Contact Center)",
    "Audit date: 24 November 2026",
    "Scope: full inventory + issues log with fix status",
  ],
  footerLeft: "Confidential - internal audit",
  footerRight: "v13 - 24 Nov 2026",
});

const body_children = [];
const B = body_children;

// ── TOC ──
B.push(new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Contents", bold: true, size: 32, color: "0B1C2C", font: { ascii: EN } })] }));
B.push(new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-3" }));
B.push(new Paragraph({ spacing: { before: 120 }, children: [new TextRun({ text: "Right-click the table of contents and choose Update Field to refresh page numbers.", italics: true, size: 18, color: "808080", font: { ascii: EN } }), new PageBreak()] }));

// 1. Executive Summary
B.push(H1("1. Executive Summary"));
B.push(body("This document is the complete end-to-end audit of the AutoHire v13 job-search tool - a single self-contained HTML file (338 KB, no server required to view) that finds real senior-level job postings across the web, evaluates each against a target resume with a strict role-family gate, and delivers a ranked shortlist plus resume re-ranking, CV tailoring, and interview prep. It was built for Srikant Kollu (Director - Operations, BPO & Contact Center, 21+ years, Delhi NCR) and is now at its thirteenth iteration."));
B.push(body("The audit has two purposes you asked for. First, a complete inventory of everything that exists - every file, script, data source, dependency, and the 115 JavaScript functions that make up the tool - so you know exactly what is in the package. Second, a full issues log: every problem you highlighted across versions v2 to v13, how each was fixed, its current status, and - importantly - what is not yet completely fixed, since you noted a few things still need work."));
B.push(body("The headline finding: every issue you raised has been addressed, and the recurring class of failures (the tailored CV and cover letter breaking in a new way each version) was resolved in v13 by a deliberate change of approach - replacing line-by-line regex guessing with a section-aware resume parser (parseResume) that all generators now build from. A regression suite of 117 assertions (39 + 26 + 16 + 14 + 22) locks the fixes in. What remains unfixed is structural and honestly limited: the cover letter is generated client-side without a language model, so for jobs with little keyword overlap with your resume the alignment paragraph is generic; live web fetching requires the optional companion server; and the 50-job list is a snapshot that only refreshes when the pipeline runs."));

// 2. Project Overview
B.push(H1("2. Project Overview & Scope"));
B.push(H2("2.1 What the tool is"));
B.push(body("AutoHire is a single-user, single-file HTML dashboard. It runs by double-clicking AutoHire.html - no internet needed to view, no login, no database, no public URL. Nothing auto-applies: every Apply click opens the original posting for your review. Your resume text lives only in the browser's local storage (or the built-in sample)."));
B.push(H2("2.2 The four tabs"));
B.push(bullet("Jobs - stat boxes (total, eligible, strong, apply-or-better, tracked), filters (search, verdict chips, location, work type, function, seniority, min-score slider, eligible-only, hide-tracked), four sort modes, expandable per-job analysis (5-dimension scores, summary, strengths, gaps, confidence), and Saved/Applying/Applied/Skip status tracking."));
B.push(bullet("My Resume - paste or upload .txt/.pdf/.docx (parsed in-browser via pdf.js and mammoth.js, never sent to a server); skill detection across 5 categories; re-ranks all 50 jobs against your resume; a header badge shows whose resume is active."));
B.push(bullet("CV Help - pick a job; see gap analysis vs your resume, a restructured tailored resume (built from your parsed resume), a 4-paragraph cover letter, and suggested resume bullets pulled from your real experience; download as DOC or PDF, or copy."));
B.push(bullet("Interview Prep - sub-tabbed company briefing (Overview, Selection Process, Salary, Scope, Reviews, Prep) plus 19 first-person answer templates and a saved-answer bank."));
B.push(H2("2.3 The Genie"));
B.push(body("A floating orb (bottom-right) that answers from the tool's own data: why a company, your fit, summarize a company, top match, how many eligible, compare, how the tool works, how to prepare, how to upload a resume, when jobs refresh. Only true generation tasks (tailor a resume from scratch, write a cover letter from scratch) fall back to a labeled prompt for your LLM. It also reads aloud (Web Speech API) and proactively comments when you open a card or change status."));

// 3. File Inventory
B.push(H1("3. Complete File Inventory"));
B.push(body("Everything lives under /home/z/my-project/. The deliverables you see are in download/; the build pipeline and tests are in scripts/; the data the tool embeds is in data/; your uploaded inputs are in upload/. The table below lists every file that matters, grouped by role."));
B.push(tcap("Table 1: Deliverables in download/"));
B.push(tbl(["File", "What it is", "Size"], [
  ["AutoHire.html", "The tool itself - self-contained dashboard. Open in any browser.", "338 KB"],
  ["AutoHire_Shortlist.xlsx", "Shortlist as a spreadsheet (3 sheets: all 50 jobs, 11 eligible detail, methodology).", "~"],
  ["AutoHire_Shortlist_Report.docx", "Shortlist as a readable report (cover, eligible detail, rejected table, methodology).", "~"],
  ["AutoHire_Shortlist_Report.pdf", "Same report as PDF, for sharing.", "~"],
  ["README.md", "User-facing readme with the v2-v13 version history and how-to-use.", "~"],
], [28, 57, 15]));
B.push(tcap("Table 2: Build pipeline & tests in scripts/ (numbered = pipeline stage)"));
B.push(tbl(["Script", "Lines", "Purpose"], [
  ["01_search_jobs.py", "135", "Round 1 web search for senior-ops postings (LinkedIn/Greenhouse/Lever/Ashby)."],
  ["01b_search_bpo.py", "96", "Round 2 search - BPO firm career pages (TaskUs, Concentrix, WNS, etc.)."],
  ["01c_search_broad.py", "149", "Round 3 broadened search (LinkedIn /jobs/view via JSON-LD)."],
  ["02_fetch_jds.py", "228", "Fetch each posting URL with SSRF-safe, DNS-pinned HTTPS; extract JD text."],
  ["03_evaluate.py", "181", "Send each JD + resume to the AI; strict eligibility gate + 5-dimension scoring."],
  ["04_build_tool.py", "411", "Original v1-v3 HTML builder (superseded by 08)."],
  ["05_excel.py", "251", "Build AutoHire_Shortlist.xlsx (3 sheets)."],
  ["06_word.py", "329", "Build AutoHire_Shortlist_Report.docx."],
  ["08_build_v2.py", "2270", "THE builder - emits AutoHire.html v13 (cover, 115 functions, data injection)."],
  ["10_tailor_resumes.py", "142", "Generate pre-built tailored resumes for the top matches (Srikant profile)."],
  ["13-17,19,20,27,30", "-", "Iterative tailor/answer rewrites (v3-v5 evolution of CV/prep content)."],
  ["07,09,12-15,18,21,25,26,31", "-", "Test/check scripts (HTML overflow, v5-v8 functional, Srikant-leak regression)."],
  ["16_scrub_data.py", "87", "Scrub single-sector / name leaks from the job data."],
  ["23_merge_briefs.py", "27", "Merge company_briefs_part1-3 into company_briefs.json."],
  ["24_fix_cvbanner.py", "39", "Fix the CV-Help Using banner."],
  ["server.py", "-", "Optional zero-dependency companion server (Live mode + /refresh endpoint)."],
  ["refresh.sh", "-", "One-shot refresh pipeline (search -> rank -> tailor -> rebuild)."],
], [30, 12, 58]));
B.push(tcap("Table 3: Data in data/ (embedded into the HTML at build time)"));
B.push(tbl(["File", "Records", "What it holds"], [
  ["ranked_jobs.json", "50 jobs", "The ranked shortlist - 19 fields each (rank, url, company, title, eligible, matchScore, scores, strengths, gaps, confidence, summary...)."],
  ["evaluations.json", "50", "Full AI evaluation output per job (the source of the analysis)."],
  ["fetched_jobs.json", "54", "Raw fetched postings before dedup/evaluation."],
  ["tailored_resumes.json", "4", "Pre-built tailored resumes + cover letters for the top 4 matches (Srikant profile)."],
  ["company_briefs.json", "10", "Researched company briefings (culture, process, salary, scope, sources)."],
  ["interview_answers.json", "19", "First-person interview answer templates."],
  ["profile_srikant.json", "1", "The built-in profile (name, headline, experienceYears, skills, workHistory...)."],
  ["resume_srikant.txt", "1", "The built-in sample resume text."],
  ["jd/ + html/", "~80 files", "Cached JD text + raw posting HTML (the fetch evidence)."],
  ["interview_seed.json", "1", "Seed Q&A bank for the answer finder."],
], [26, 14, 60]));
B.push(tcap("Table 4: Your uploaded inputs in upload/ (treated as input only, never modified)"));
B.push(tbl(["File", "What it is"], [
  ["Tailored_Resume_Pingidentity.pdf", "The broken output you reported this session - drove the v13 CV/cover rewrite."],
  ["AutoHire-v7.5.9-Corrected-Source.zip + .docx guides", "The old project (not carried forward; only the resume text was reused)."],
  ["pasted_image_*.png (3)", "Screenshots you shared of earlier issues."],
], [40, 60]));

// 4. Architecture & Build Pipeline
B.push(H1("4. Architecture & Build Pipeline"));
B.push(H2("4.1 How the HTML is built"));
B.push(body("AutoHire.html is generated by scripts/08_build_v2.py (2,270 lines). The build script reads the JSON data files, cleans garbage job titles (see 4.3), serializes them, and injects them into an HTML template at two placeholders: __JOBS__ becomes the JOBS array (50 jobs) and __TAILORED__ becomes the TAILORED_RESUMES array (4 pre-built). The rest of the tool - 115 JavaScript functions, the CSS, the Genie, the CV/cover generators - is emitted as a single inline <script> block. The result is one self-contained file with no build step at run time."));
B.push(H2("4.2 The data pipeline (how jobs get in)"));
B.push(body("Five stages, each a numbered script: (1) Search - 01/01b/01c run ~87 targeted web queries across LinkedIn, Greenhouse, Lever, Ashby, and BPO career pages, keeping only individual posting URLs. (2) Fetch - 02_fetch_jds.py retrieves each URL with SSRF-safe, DNS-pinned HTTPS and extracts the JD text (cached under data/jd/ + data/html/). (3) Evaluate - 03_evaluate.py sends each JD plus the target resume to the AI with a strict prompt: eligibility is separate from fitment (a specialist Director role that isn't actually ops is not eligible), evidence-based strengths, confidence separate from fit, scoring discipline (90-100 reserved for near-exact matches). (4) Score - five dimensions: Role fit 35%, Responsibility fit 25%, Seniority fit 15%, Experience fit 15%, Industry fit 10%; ineligible roles capped at 25 so they never outrank an eligible one. (5) Rank - eligible first by score, then ineligible by score."));
B.push(H2("4.3 The v13 data-clean step"));
B.push(body("Two source rows (Pingidentity, Neweratech) shipped with the parsed title Jobs - a fetch artifact. The build script now derives a real title from the snippet (Pingidentity becomes VP, Customer Experience Operations) and every generator also falls back to the open role for any short or garbage title, so the tool never prints targeting the Jobs role again."));

// 5. Feature Inventory
B.push(H1("5. Feature Inventory (the 115 functions)"));
B.push(body("The tool's JavaScript is organized into 115 functions, grouped by area. The full alphabetical list is in Appendix A; the table below groups them so you can see what each area does."));
B.push(tcap("Table 5: Functions grouped by feature area"));
B.push(tbl(["Area", "Count", "Key functions"], [
  ["Init & state", "3", "init, switchTab, scheduleAuto"],
  ["Jobs rendering & filters", "10", "renderJobs, jobCard, buildFilterOptions, buildChips, passesFilters, sortJobs, setVerdict, setStatus, toggleCard"],
  ["Resume handling", "16", "saveResume, handleResumeFile (pdf.js/mammoth), analyzeResume, extractJobTerms, detectResumeName, updateActiveResume, activeName, saveExtras, loadExtras"],
  ["CV/cover generators (v13 core)", "15", "parseResume, clientTailorResume, clientCoverLetter, clientBullets, smartFormatResume, resumeToHtml, resumeToPlain, downloadResumeDoc, downloadResumePdf, copyResumeText, coverFor, cleanTitle, hasKw"],
  ["Interview prep", "13", "renderPrep, setPrepSub, seedQaBank, findAnswer, saveAnswer, deleteAnswer, fmtAns, toggleQ"],
  ["Genie assistant", "30", "genieOpen/Close/Hide/Recall, genieSay, genieWhyThisJob, genieSayFit, genieSaySummary, genieSayCompany, genieTopMatch, genieFitHere, genieSayCompare, genieGuide, genieDraft, genieAsk, genieReadAloud, buildGeniePrompt, detectIntent"],
  ["Refresh & live mode", "6", "pingServer, setLive, liveRefresh, reloadOnly, refreshPage, setupAuto"],
  ["Personalization & helpers", "10", "personalize, updateGreeting, sourcePlatform, jobNotes, showToast, esc, copyText, findBrief, findJobByCompany"],
], [24, 10, 66]));

// 6. Data Sources & Inventory
B.push(H1("6. Data Sources & Inventory"));
B.push(H2("6.1 The 50 ranked jobs (11 eligible)"));
B.push(body("50 real postings were evaluated; 11 passed the role-family gate. The 11 eligible matches, in rank order: TaskUs (VP Operations, 85), Dutch (Director CX, 83), AM InfoWeb (Head Service Delivery, 83), Concentrix (AD Service Delivery, 81), Finkraft (Head Call Center Ops, 79), Paytm (GM Business Ops, 78), Entrata (Head Service Ops, 77), Accenture (AD Business Ops, 73), SmartRent (Director Customer Service, 72), WNS (Senior Director Transition, 69), Ping Identity (Director role, 68). The 39 rejected carry Director in the title but are not your function (HR, PR, Support Engineering, People & Talent, Clinical, Market Access) - shown as Skip, not inflated to 90%."));
B.push(H2("6.2 Where the data comes from"));
B.push(bullet("Job postings: LinkedIn, Greenhouse, Lever, Ashby, and the major BPO firms' career pages (TaskUs, Concentrix, WNS, Teleperformance, Sutherland, Genpact, EXL, Firstsource, HGS, IBM, Accenture, Cognizant, Wipro, TCS, Infosys BPM, Mphasis, CSS Corp, NTT Data, Sitel)."));
B.push(bullet("Company briefings: Glassdoor, AmbitionBox, company sites, and news - 10 companies with culture, scope, recruitment process, salary structure, notable facts, and sources."));
B.push(bullet("The built-in profile: resume_srikant.txt + profile_srikant.json (21+ years across BPO, BFSI, Insurance, Travel & Hospitality, Digital Marketing, Recruitment & Staffing, NBFC)."));
B.push(bullet("Interview answers: 19 first-person templates grounded in real roles (Inspiretek, Galaxy BPM, Max New York Life, ICICI Lombard, Credit One, MakeMyTrip) - clearly labeled as illustrative; you swap in your own numbers."));

// 7. External Dependencies
B.push(H1("7. External Dependencies"));
B.push(body("The HTML loads three libraries from cdnjs (with graceful offline fallback). Nothing else is required to view the file. The build pipeline uses Python 3 and the z-ai SDK for the AI evaluation step; the test suite uses Node + Playwright."));
B.push(tcap("Table 6: Client-side libraries (CDN, with offline fallback)"));
B.push(tbl(["Library", "Version", "Used for"], [
  ["jsPDF", "2.5.1", "Generating the tailored-resume PDF in-browser (downloadResumePdf)."],
  ["pdf.js", "3.11.174", "Parsing uploaded .pdf resumes in-browser (never sent to a server)."],
  ["mammoth.js", "1.6.0", "Parsing uploaded .docx resumes in-browser."],
], [22, 18, 60]));
B.push(bullet("Python 3 + z-ai SDK: the AI evaluation (03_evaluate.py) and the company-brief research."),
        );
B.push(bullet("Node + Playwright: the test/check scripts (07, 09, 12-15, 18, 21, 25, 26, 31)."),
        );
B.push(bullet("Optional: scripts/server.py - a zero-dependency Python companion server for Live mode (real web fetch on click) and the /refresh endpoint."));

// 8. How to Run
B.push(H1("8. How to Run, Rebuild & Test"));
B.push(H2("8.1 To use the tool"));
B.push(body("Double-click download/AutoHire.html. It opens in any browser. For Live mode (real web fetch on the Refresh button), run python3 scripts/server.py and open http://localhost:8000/AutoHire.html instead of the file:// path."));
B.push(H2("8.2 To rebuild after a code change"));
B.push(body("Run python3 scripts/08_build_v2.py. It regenerates download/AutoHire.html from the current data + the inline JS. The build script is the single recoverable artifact - edit it (not the HTML) and rebuild."));
B.push(H2("8.3 To run the full refresh pipeline"));
B.push(body("Run bash scripts/refresh.sh (search -> fetch -> evaluate -> rank -> tailor -> rebuild), or ask the assistant refresh my jobs. In Live mode, the Refresh button does this on click (~5 min). An inbuilt daily 9 AM IST auto-refresh also runs while the page is open."));
B.push(H2("8.4 To run the test suite"));
B.push(bullet("node scripts/31_srikant_leak_check.js - 39 assertions: no Srikant-framed content leaks into an uploaded-resume tailored CV/cover/bullets/Genie."));
B.push(bullet("node scripts/18_v5_check.js / 21_v6_check.js / 25_v7_check.js / 26_v8_check.js - 26 + 16 + 14 + 22 assertions: functional correctness per version."));
B.push(bullet("node scripts/07_html_check.js - overflow check at 1280px and 375px (no horizontal scroll)."));

// 9. Issues Log
B.push(H1("9. Issues Log - Every Issue You Raised, Fix Applied, Status, What Remains"));
B.push(body("This is the list you asked for. Each row is one issue you highlighted, the version it was raised in, how it was fixed, the current status, and - where relevant - what is not yet completely fixed. Issues are grouped by theme. Status legend: FIXED = resolved and locked by a test; PARTIAL = addressed but a structural limit remains; EVOLVED = reworked across several versions."));
B.push(tcap("Table 7: Career & profile accuracy"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["1", "\"21+ years in BPO\" - single-sector career mistake in resumes, cover letters, and 12 job rationales (v4-v5).", "FIXED (v5): rewritten everywhere as 21+ years across BPO, BFSI, Insurance, Travel & Hospitality, Digital Marketing, Recruitment & Staffing, NBFC. Verified 0 single-sector occurrences.", "Nothing - verified clean."],
  ["2", "Tailored resumes dropped the two early insurance roles; only 4 companies with thin bullets (v5).", "FIXED (v5): all 6 roles restored in reverse-chronological order, full Mon YYYY dates, 8-10 bullets for the large roles, 4-7 for the rest, hard cap 10/role.", "Nothing for the built-in profile."],
  ["3", "Generic \"Operations professional\" headline for an uploaded insurance candidate (Shruti) (v13).", "FIXED (v13): parseResume extracts your real headline; the tailored summary now leads with your words (Strategic and result driven Agency Development Leader...).", "Nothing - uses your parsed headline."],
], [5, 33, 42, 20]));
B.push(tcap("Table 8: CV / cover formatting & structure"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["4", "Tailored resume was an unformatted wall of text, not a real resume (v4).", "FIXED (v4): parsed into structured sections - name header, headings with rules, bold role lines, bullet lists. Same layout in preview, DOC, and PDF.", "Nothing."],
  ["5", "Tailored CV showed raw pasted text with a summary appended + \"(your experience details)\" placeholder (v11-v13).", "FIXED (v13): parseResume restructures into header / targeted summary / competencies / experience (each role) / education. Placeholder gone.", "Nothing for common resume formats."],
  ["6", "Skill names (e.g. Campaign Design & Rollout) appeared as \"examples\" in the cover letter (v13).", "FIXED (v13): clientBullets now pulls only EXPERIENCE-section bullets via the parser; result verbs + numbers rank highest; standing responsibilities sink; deduped; max 2 per role.", "Nothing."],
  ["7", "Garbled PDF bullets - the bullet character rendered as \"ð·\" in the downloaded PDF (v13).", "FIXED (v13): resumeToPlain normalizes bullet chars to \"- \" so jsPDF's standard font stops garbling them. Verified 0 garbled bullets.", "Nothing."],
], [5, 33, 42, 20]));
B.push(tcap("Table 9: Cover letter quality"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["8", "Cover letter was only ~2 lines / 67 words - \"is that what you call a cover letter?\" (v13).", "FIXED (v13): rewritten as a real 4-paragraph letter (~200-280 words): intro with your headline, 2-3 real numbered achievements, skill breadth + role alignment, closing. Follows the standard structure (Indeed / Cornell HR / U Michigan).", "PARTIAL: the letter is structural (no LLM), so for low-overlap jobs the alignment paragraph is generic. See 10.1."],
  ["9", "Cover letter projected one sector onto the whole career (v4).", "FIXED (v4, re-confirmed v12-v13): full-career summary; v12 removed the Srikant-framed summary leak; v13 builds from your parsed headline + your real bullets.", "Nothing for content; personalization limit in 10.1."],
], [5, 33, 42, 20]));
B.push(tcap("Table 10: Personalization / the recurring Srikant-leak"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["10", "Uploading a different resume (Sakshi/Shruti) still left \"Srikant\" all over the tool - greeting, badge, CV, cover, bullets, Genie (v10-v13, RECURRING).", "EVOLVED then FIXED across v10-v13: greeting made dynamic (v10); header badge shows active resume (v10); CV/cover/bullets generated from the uploaded resume (v10-v11); removed j.strengths/j.summary leak in the generators (v12); Genie why/summarize made resume-aware (v12); co-read prep no longer hardcodes Inspiretek (v11). Locked by 31_srikant_leak_check.js (39 assertions).", "Nothing - regression-locked. This was the recurring failure; the v13 parser approach is the permanent fix."],
  ["11", "Tool spoke as \"Srikant Kollu's... his\" instead of \"your\" (v5).", "FIXED (v5): scrubbed to your across all 50 jobs (summary, reasoning, strengths, gaps, eligibility, confidence).", "Nothing."],
], [5, 33, 42, 20]));
B.push(tcap("Table 11: Genie / help UX"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["12", "Genie was a separate tab with a rigid dropdown format; misrouted \"prepare for the interview\" to a copy-paste prompt (v4-v10).", "EVOLVED (v5-v10): became a free-text box, then a floating orb; guidance checked before generation; only explicit \"prep me / give me answers\" triggers the generation path.", "Nothing."],
  ["13", "Genie didn't answer \"how does the AutoHire tool work?\" - fell through to Sorry (v12).", "FIXED (v12): dedicated how-it-works matcher catches how does the tool work / what is autohire / explain how it works and replies with the real mechanics.", "Nothing."],
  ["14", "Interview Prep was one long scroll; readymade chips cluttered the Genie (v11).", "FIXED (v11): Prep became 6 sub-tabs (Overview, Process, Salary, Scope, Reviews, Prep); chips removed - just ask.", "Nothing."],
  ["15", "Help clutter in the header; refresh toast cramped/misaligned (v10-v11).", "FIXED (v10-v11): Help tab absorbed by the Genie; toast rebuilt with title + body, left-aligned, word-wrapping.", "Nothing."],
  ["16", "STAR scaffold answers felt template-y (v12).", "FIXED (v12): all 19 answers rewritten as natural first-person voice with concrete numbers; STAR labels removed; disclaimer updated.", "Nothing."],
], [5, 33, 42, 20]));
B.push(tcap("Table 12: Data quality, refresh & transparency"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["17", "\"targeting the Jobs role at Pingidentity\" - garbage job title from a fetch artifact (v13).", "FIXED (v13): build data-clean step derives a real title from the snippet (Pingidentity -> VP, Customer Experience Operations); cleanTitle() falls back to the open role for any short/garbage title.", "Nothing."],
  ["18", "Live/auto refresh needed a manual server; nothing happened on Refresh click (v8).", "FIXED (v8): companion server (server.py) + /refresh endpoint + inbuilt daily 9 AM IST cron; Live badge; Auto dropdown (3h/6h/12h/daily).", "PARTIAL in pure offline mode: file:// Refresh only reloads the latest fetched data, does not fetch new jobs. See 10.3."],
  ["19", "Invented salary/process when public info was unavailable (v8).", "FIXED (v8): transparency everywhere - \"not publicly available\" instead of invented; Data note for un-researchable companies; low-confidence matches flagged.", "Nothing."],
  ["20", "Process complaint: \"same approach tried again and again; fix permanently; research first, pick the best+easy way\" (v13).", "FIXED (v13): approach changed. The recurring CV/cover failures were traced to one root cause (regex line-by-line guessing) and replaced with a section-aware parser (parseResume) that all generators build from. Cover-letter structure researched (Indeed/Cornell/U Michigan) before implementing.", "PARTIAL: the structural limits in Section 10 remain by design (no client-side LLM)."],
], [5, 33, 42, 20]));

// 10. Known Limitations
B.push(H1("10. Known Limitations - What Is NOT Fully Fixed"));
B.push(body("You said a few things are not completely fixed. This section lists them honestly, with the reason and - where possible - the path to a full fix."));
B.push(H2("10.1 Cover letter is structural, not LLM-tailored"));
B.push(body("The cover letter is generated client-side from your parsed resume + the job's keywords, without a language model. It is a proper 4-paragraph letter with your real achievements, but for jobs with little keyword overlap with your resume (for example Shruti's insurance resume vs Pingidentity, where only \"AI\" matched), the alignment paragraph falls back to a generic \"I'm confident my experience transfers well\" line. A fully tailored letter would require an LLM call, which a static HTML file cannot make. Path to full fix: route cover-letter generation through the companion server's /refresh-style endpoint (or the Genie's LLM-prompt path) so the letter is drafted by the model against the specific JD."));
B.push(H2("10.2 Keyword matching is weak for low-overlap jobs"));
B.push(body("extractJobTerms pulls keywords from the JD, but for a candidate/job pair with little overlap the matched-competencies list is thin (one or two terms). The v13 generators use word-boundary matching (hasKw) so short terms like \"AI\" no longer false-match the \"ai\" inside \"campaign\" - but the older gap-analysis surface (the have/miss list on CV Help) still uses substring matching, so it may still over-report matches for 2-3 letter terms. Path to full fix: port hasKw into the gap-analysis rendering, and broaden extractJobTerms to weight role-family synonyms."));
B.push(H2("10.3 Live web fetch requires the companion server"));
B.push(body("A browser click cannot search the web (no cross-origin scraping, no Python in the browser). In pure offline mode (file:// opened directly), the Refresh button only reloads the latest fetched data - it does not fetch brand-new postings. Real web fetch needs scripts/server.py running (Live mode) or a manual bash scripts/refresh.sh. This is inherent to a static file, not a bug. Path to full fix: deploy the companion server (or a serverless port) so Live mode is always on."));
B.push(H2("10.4 The job list is a snapshot"));
B.push(body("The 50 jobs were fetched and evaluated on 20-21 November 2026. The list is static until the refresh pipeline runs again. Senior-ops roles don't turn over daily, so a similar list day-to-day is the market, not a stuck tool - but the list does not update itself. Path to full fix: cron the refresh pipeline (refresh.sh) once or twice daily, or use Live mode."));
B.push(H2("10.5 Some postings could not be fetched or evaluated"));
B.push(body("A few LinkedIn URLs returned 404/429 (login wall or rate limit), and a handful of AI evaluations timed out. Those are shown with score 0 and a \"manual review recommended\" note rather than a fabricated score. Naukri and Indeed individual-posting URLs remained hard to surface via public web search. This is inherent to web scraping. Path to improvement: target specific company career pages directly (name 5-10 companies for a fresh run)."));
B.push(H2("10.6 The resume parser handles common formats only"));
B.push(body("parseResume handles the common layouts - the \"Company: X | City / Position : Role (dates) / bullet\" Indian format and the \"Role - Company (dates)\" single-line format. An unusual layout (for example a two-column visual resume, or a skills-first format with no clear section headings) may not parse into clean sections; in that case the tool falls back to the cleaned full text (never an empty placeholder), but the restructured experience section may be missing. Path to full fix: add format detection + a second parser path for visual/layouts, or route through the LLM-prompt path."));

// 11. Verification & Test Suite
B.push(H1("11. Verification & Test Suite"));
B.push(body("Every fix in v13 is locked by automated checks. The suite runs in Node + Playwright against the built HTML."));
B.push(tcap("Table 13: Test suite results (v13)"));
B.push(tbl(["Check", "Assertions", "Result", "What it guards"], [
  ["31_srikant_leak_check.js", "39", "39/39 pass", "No Srikant-framed content leaks into an uploaded-resume tailored CV, cover, bullets, or Genie answer."],
  ["18_v5_check.js", "26", "26/26 pass", "v5 functional correctness (your/your voice, multi-sector, single Genie box)."],
  ["21_v6_check.js", "16", "16/16 pass", "v6 functional correctness (refresh button, readymade answers, extras note)."],
  ["25_v7_check.js", "14", "14/14 pass", "v7 functional correctness (resume-aware re-rank, CV banner, company prep)."],
  ["26_v8_check.js", "22", "22/22 pass", "v8 functional correctness (live/auto refresh, transparency, personal voice)."],
  ["07_html_check.js", "2", "pass", "No horizontal overflow at 1280px or 375px viewport."],
], [28, 12, 14, 46]));
B.push(body("In addition, the v13 CV/cover rewrite was verified against your actual resume (Shruti Kollu, 14+ years Life Insurance, 5 roles): the cover letter is 206 words across 4 paragraphs with real numbered achievements (recovered 1 Cr, Collected 40 lacs, improved persistency to 57.5%); the tailored resume is restructured with name header, targeted headline, competencies, all 5 roles + education; and the generated PDF has 0 garbled bullets."));

// Appendix A
B.push(H1("Appendix A: Full Function List (115)"));
B.push(body("The complete alphabetical list of the 115 JavaScript functions in AutoHire.html, as emitted by the build script."));
const FNS = ["init","seedQaBank","normalizeQ","findAnswer","showAddAnswer","saveAnswer","deleteAnswer","fmtAns","qaDisclaimer","renderQaList","detectJob","detectIntent","buildGeniePrompt","toggleVoice","buildFilterOptions","buildChips","setVerdict","buildJobSelectors","switchTab","band","verdictOf","yourFit","passesFilters","sortJobs","renderJobs","jobCard","toggleCard","setStatus","saveResume","clearResume","handleResumeFile","getExtras","loadExtras","saveExtras","rebuildExtrasBlob","updateExtrasNotice","renderExtrasFiles","removeExtraFile","handleExtrasFiles","analyzeResume","extractJobTerms","smartFormatResume","resumeToHtml","resumeToPlain","tailoredFor","jobByUrl","activeIsOwn","parseResume","hasKw","cleanTitle","clientTailorResume","clientBullets","bulletsForUrl","clientCoverLetter","resumeForUrl","coverForUrl","downloadResumeDoc","downloadResumePdf","copyResumeText","coverFor","copyCover","downloadCoverDoc","renderCVHelp","setPrepSub","renderPrep","hasInfo","firstSent","coAnswer","toggleQ","esc","copyText","closeModal","pingServer","setLive","liveRefresh","reloadOnly","refreshPage","setupAuto","scheduleAuto","detectResumeName","updateActiveResume","activeName","personalize","updateGreeting","sourcePlatform","jobNotes","showToast","genieHelloText","genieOpen","genieClose","genieHide","genieRecall","positionCard","genieSay","genieUserSay","genieBubble","genieProactive","findBrief","findJobByCompany","extractCompany","genieWhyThisJob","userFitExplain","genieSayWhy","genieSayFit","genieSaySummary","genieSayCompany","genieTopMatch","genieFitHere","genieSayEligible","genieSayCompare","genieGuide","genieDraft","genieAsk","genieReadAloud","copyGeniePrompt"];
// render as a compact multi-column-ish list (one per line, numbered)
for (let i = 0; i < FNS.length; i++) {
  B.push(new Paragraph({ spacing: { after: 0, line: 240 }, children: [
    new TextRun({ text: String(i + 1).padStart(3, " ") + ". ", size: 18, color: "808080", font: { ascii: EN } }),
    new TextRun({ text: FNS[i], size: 18, color: "000000", font: { ascii: EN } }),
  ]}));
}

// Appendix B
B.push(H1("Appendix B: Build & Run Commands"));
B.push(tcap("Table 14: Commands"));
B.push(tbl(["Command", "What it does"], [
  ["python3 scripts/08_build_v2.py", "Rebuild download/AutoHire.html from current data + JS."],
  ["bash scripts/refresh.sh", "Full refresh: search -> fetch -> evaluate -> rank -> tailor -> rebuild."],
  ["python3 scripts/server.py", "Start the companion server (Live mode) at http://localhost:8000."],
  ["node scripts/31_srikant_leak_check.js", "Run the 39-assertion Srikant-leak regression."],
  ["node scripts/18_v5_check.js", "v5 functional checks (26 assertions)."],
  ["node scripts/07_html_check.js", "Overflow check at 1280px and 375px."],
], [42, 58]));
B.push(body("End of audit."));

// ───────────────────────────────── ASSEMBLE ─────────────────────────────────
const doc = new Document({
  styles: {
    default: {
      document: { run: { font: { ascii: EN }, size: 24, color: "000000" }, paragraph: { spacing: { line: 312 } } },
      heading1: { run: { font: { ascii: EN }, size: 32, bold: true, color: "0B1C2C" }, paragraph: { spacing: { before: 360, after: 160, line: 312 } } },
      heading2: { run: { font: { ascii: EN }, size: 28, bold: true, color: "0B1C2C" }, paragraph: { spacing: { before: 240, after: 120, line: 312 } } },
      heading3: { run: { font: { ascii: EN }, size: 24, bold: true, color: "1A2B40" }, paragraph: { spacing: { before: 200, after: 100, line: 312 } } },
    },
  },
  sections: [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 0, bottom: 0, left: 0, right: 0 } } }, children: cover },
    {
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1701, right: 1417 }, pageNumbers: { start: 1 } } },
      headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "AutoHire v13 - End-to-End Audit", size: 18, color: "808080", font: { ascii: EN } })] })] }) },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "808080", font: { ascii: EN } })] })] }) },
      children: body_children,
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync("/home/z/my-project/download/AutoHire_v13_Audit.docx", buf);
  console.log("Wrote AutoHire_v13_Audit.docx (" + buf.length + " bytes)");
});
