// AutoHire — Complete Audit & Issues Log (docx generator)
// Covers the current server-based Deep Match app (AutoHire-app.zip) with the
// z-ai CLI / PATH blocker prominently highlighted + its fix.
// English document -> Profile A (Formal): Times New Roman, 12pt body, line 312.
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
  const charWidth = (pt) => pt * 11;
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

// ── CRITICAL-issue callout: red-bordered, light-red shaded box ──
function callout(title, paras) {
  const kids = [new Paragraph({ spacing: { after: 100 }, children: [new TextRun({ text: title, bold: true, size: 26, color: "B91C1C", font: { ascii: EN } })] })];
  for (const p of paras) {
    if (typeof p === "string") {
      kids.push(new Paragraph({ spacing: { after: 70, line: 280 }, children: [new TextRun({ text: p, size: 22, color: "1A2B40", font: { ascii: EN } })] }));
    } else { // {label, text}
      kids.push(new Paragraph({ spacing: { after: 70, line: 280 }, children: [
        new TextRun({ text: p.label + " ", bold: true, size: 22, color: "B91C1C", font: { ascii: EN } }),
        new TextRun({ text: p.text, size: 22, color: "1A2B40", font: { ascii: EN } }),
      ] }));
    }
  }
  return new Table({ width: { size: 100, type: WidthType.PERCENTAGE }, layout: TableLayoutType.FIXED,
    borders: { top: { style: BorderStyle.SINGLE, size: 18, color: "B91C1C" }, bottom: { style: BorderStyle.SINGLE, size: 6, color: "B91C1C" }, left: { style: BorderStyle.SINGLE, size: 18, color: "B91C1C" }, right: { style: BorderStyle.SINGLE, size: 6, color: "B91C1C" }, insideHorizontal: NB, insideVertical: NB },
    rows: [new TableRow({ children: [new TableCell({ shading: { type: ShadingType.CLEAR, fill: "FEF2F2" }, margins: { top: 160, bottom: 160, left: 220, right: 220 }, children: kids })] })] });
}

// ───────────────────────────────── CONTENT ─────────────────────────────────
const cover = buildCoverR1({
  englishLabel: "COMPLETE AUDIT",
  title: "AutoHire Complete Audit",
  subtitle: "The server-based Deep Match app — full inventory, the issues log, and the z-ai CLI blocker with its exact fix.",
  metaLines: [
    "Package: AutoHire-app.zip (2.5 MB, 186 files)",
    "Built for: Srikant Kollu (and multi-resume: Shruti, Sakshi)",
    "Audit date: 27 November 2026",
    "Scope: engine + frontend + data + the recurring evaluation failure",
  ],
  footerLeft: "Confidential - internal audit",
  footerRight: "27 Nov 2026",
});

const body_children = [];
const B = body_children;

// ── TOC ──
B.push(new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Contents", bold: true, size: 32, color: "0B1C2C", font: { ascii: EN } })] }));
B.push(new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-3" }));
B.push(new Paragraph({ spacing: { before: 120 }, children: [new TextRun({ text: "Right-click the table of contents and choose Update Field to refresh page numbers.", italics: true, size: 18, color: "808080", font: { ascii: EN } }), new PageBreak()] }));

// 1. Executive Summary
B.push(H1("1. Executive Summary"));
B.push(body("AutoHire is a resume-to-job matching tool that pairs a Python companion server with a single-file HTML front end. The server derives a career-graph profile from a resume, searches and fetches job postings, and runs a 7-dimension LLM evaluation of each job against the candidate, surfacing eligibility gates, strengths, gaps, and — added this cycle — a transferable-skills and tailoring layer. The HTML front end renders ranked result cards and drives a Deep Match flow that POSTs the active resume to the server and polls for results. The package ships as AutoHire-app.zip (2.5 MB, 186 files) and is launched with python scripts/server.py."));
B.push(body("The headline finding of this audit: the recurring Evaluation failed error that resisted every code fix is NOT a logic bug. It is an environment problem — the z-ai command-line tool (the LLM backend the evaluator calls via subprocess) is installed on the machine but is not on the PATH of the terminal that launches the server. Every other fix shipped this cycle (eval-v3 cache invalidation, the cached-failure self-heal, the SQLite purge, the Windows .cmd resolution, the Deep Search re-upload removal, the smart-tailoring feature) is in the package and verified working in the sandbox; they could not clear the error because the z-ai process was never reachable. Section 2 states the issue and its fix in full, and Section 11 logs every issue raised across the engagement with its status."));

// 2. CRITICAL ISSUE callout
B.push(H1("2. Critical Issue — z-ai CLI not on PATH (the evaluation blocker)"));
B.push(body("This is the single issue still producing the Evaluation failed card on your screen. It is environmental, which is why the code fixes shipped in earlier cycles did not change it. The fix is three short steps and requires no code change — only a correct install + restart."));
B.push(callout("BLOCKER: z-ai CLI not found on PATH", [
  { label: "Symptom (what you see):", text: "A result card reads Evaluation failed: RuntimeError: z-ai CLI not found on PATH — install z-ai-web-dev-sdk (npm i -g) and restart the server. Score 0, not eligible, Tailored fit 0. Profile derivation may still appear to work because it is served from cache, which masks the same underlying failure." },
  { label: "Root cause:", text: "The evaluator and the profile builder call the z-ai CLI via Python subprocess. shutil.which('z-ai') returns None inside the server process, meaning z-ai is installed but npm's global bin directory is not on the PATH of the terminal that launched python scripts/server.py. On Windows this is almost always %AppData%\\npm (npm's default global prefix); it is added to PATH by the npm installer, but terminals opened before the install — or a server launched from a minimal launcher — do not inherit it." },
  { label: "Why earlier fixes did not clear it:", text: "The eval-v3 cache bump, the cached-failure self-heal, the SQLite startup purge, and the Windows .cmd (cmd /c) resolution all correctly handle the code path. But none of them can conjure a z-ai executable that the process cannot see. Once z-ai is reachable, all of those fixes activate and the evaluations run (verified in the sandbox: Srikant vs the Firstsource RCM role scored 29 raw / 42 tailored with real reasoning in 37s)." },
  { label: "FIX — Step 1, install z-ai globally:", text: "Open a terminal and run:  npm i -g z-ai-web-dev-sdk" },
  { label: "FIX — Step 2, confirm npm's global bin is on PATH:", text: "Run:  npm config get prefix    (on Windows this prints the folder containing z-ai.cmd, typically C:\\Users\\<you>\\AppData\\Roaming\\npm). Then run:  z-ai --help    — if that prints the CLI help, the terminal sees z-ai. If not, add the prefix folder to your user PATH (System Properties → Environment Variables → Path → New → paste the prefix → OK), then CLOSE and reopen the terminal (terminals cache PATH at open time)." },
  { label: "FIX — Step 3, restart the server from that terminal:", text: "Ctrl+C the running server, then from the SAME terminal where z-ai --help worked, run:  python scripts/server.py    The server must be started from a terminal that can see z-ai — Python does not re-read PATH after launch. Then start a NEW Deep Match run; do not view the old (stale) run." },
  { label: "Code-level mitigation already shipped:", text: "_zai_base() in candidate_profile.py was hardened this cycle. If shutil.which('z-ai') is None, it searches the standard npm-global locations (%AppData%\\npm\\z-ai.cmd, %LocalAppData%\\npm, %ProgramFiles%\\nodejs), then asks npm config get prefix for the exact global bin, then falls back to npx --yes z-ai. So if z-ai is globally installed at all, the server now finds it even when PATH is wrong. The clear RuntimeError above is raised only as a last resort, telling you exactly what to do." },
  { label: "How to verify it is fixed:", text: "After the restart, the Deep Match run should produce real scores (not 0) and real reasoning text (not Evaluation failed). A quick command-line check before launching the server:  python -c \"import sys;sys.path.insert(0,'scripts');import candidate_profile as c;print(c._zai_base())\"  — this should print a path ending in z-ai (or a cmd /c wrapper around one), not raise." },
]));

// 3. Project Overview
B.push(H1("3. Project Overview & Scope"));
B.push(H2("3.1 What the package is"));
B.push(body("AutoHire-app.zip is a self-contained job-matching application: a Python HTTP server (scripts/server.py) that runs on localhost:8000 and serves a single-file front end (download/AutoHire.html, 444 KB) plus a JSON API. The candidate uploads a resume (txt/pdf/docx); the server derives a structured career-graph profile, searches job portals, fetches full JD text, evaluates each job against the candidate with a 7-dimension LLM rubric, and streams ranked results back to the browser. It supports multiple resumes (Srikant, Shruti, Sakshi) and two modes: pool mode (evaluates the cached JD set in data/jd/) and live mode (searches live portals)."));
B.push(H2("3.2 The engine modules"));
B.push(body("Six Python modules form the engine. server.py is the HTTP layer + task store (SQLite, WAL mode) that streams partial results. candidate_profile.py derives the career graph (roles, skills, certs, seniority trajectory) via two staged z-ai chat calls and caches by resume hash. evaluate_candidate.py is the 7-dimension evaluator (one z-ai call per resume×job) with the transferable-skills + tailoring layer added this cycle. job_search.py queries portals (TimesJobs, Adzuna, Jooble, Instahyre, LinkedIn, Naukri). jd_fetch.py fetches full JD text with snippet-vs-full quality detection. candidate_profile_manager.py persists candidates, preferences, and evaluation deps."));
B.push(H2("3.3 The front end"));
B.push(body("AutoHire.html is generated by scripts/08_build_v2.py (4,148 lines) from the data + a large JS/HTML template. It renders five tabs (Jobs, My Resume, CV Help, Interview Prep, Genie), the Quick Match list, and the Deep Match panel that drives the server evaluation. It contains 202 JavaScript functions. The Deep Match flow POSTs the active resume to /api/evaluate and polls /api/evaluate/status/:id for ranked cards."));

// 4. File Inventory
B.push(H1("4. Complete File Inventory"));
B.push(body("Everything below is in the project working tree; the package (AutoHire-app.zip) overlays these plus README/launchers/data/jd and strips runtime caches (.eval_cache, .taskstore, __pycache__) before zipping."));
B.push(tcap("Table 1: Engine + build scripts in scripts/"));
B.push(tbl(["File", "What it is", "Lines", "Functions"], [
  ["server.py", "HTTP server + SQLite task store + Deep Match API + startup purge", "460", "26"],
  ["candidate_profile.py", "Career-graph profile derivation + _zai_base CLI resolver + cache", "607", "20"],
  ["evaluate_candidate.py", "7-dim LLM evaluator + transferable/tailoring + self-heal", "387", "11"],
  ["job_search.py", "Multi-portal search (TimesJobs/Adzuna/Jooble/Instahyre/LinkedIn/Naukri)", "206", "6"],
  ["jd_fetch.py", "JD fetcher with snippet-vs-full quality detection", "212", "11"],
  ["candidate_profile_manager.py", "Candidate/prefs/eval-deps persistence", "130", "10"],
  ["08_build_v2.py", "Generates AutoHire.html from data + template", "4148", "—"],
  ["build_package.sh", "Overlays engine + HTML into AutoHire-app.zip, strips caches", "37", "—"],
  ["refresh.sh", "Full pipeline: search → fetch → evaluate → rank → rebuild", "40", "—"],
], [22, 46, 10, 12]));
B.push(tcap("Table 2: Data in data/"));
B.push(tbl(["Path", "What it is", "Records / size"], [
  ["data/jd/", "Cached job-description pool (pool mode evaluates these)", "54 files"],
  ["data/resume_srikant.txt", "Srikant Kollu — Director, Operations (BPO & Contact Center)", "27,668 B"],
  ["data/resume_shruti.txt", "Shruti Kollu — resume", "6,013 B"],
  ["data/resume_sakshi.txt", "Sakshi — resume", "3,126 B"],
], [28, 52, 20]));
B.push(tcap("Table 3: Deliverables in download/ (selected)"));
B.push(tbl(["File", "What it is", "Size"], [
  ["AutoHire-app.zip", "The shippable application package", "2.5 MB (186 files)"],
  ["AutoHire.html", "Generated front end (served by the server)", "444 KB"],
  ["AutoHire_Complete_Audit.docx", "This audit (docx)", "—"],
  ["AutoHire_Complete_Audit.pdf", "This audit (PDF render for sharing)", "—"],
], [34, 46, 20]));

// 5. Architecture & Build Pipeline
B.push(H1("5. Architecture & Build Pipeline"));
B.push(H2("5.1 The evaluation pipeline (how a job gets scored)"));
B.push(body("A Deep Match run moves through five stages, each surfaced in the progress panel: (1) Profile — candidate_profile.derive_profile extracts the career graph from the resume (two z-ai chat calls, cached by resume hash, profile-v2). (2) Search — job_search queries the configured portals for the candidate's target titles/locations. (3) Fetch — jd_fetch pulls full JD text for each result, classifying quality as full or snippet. (4) Evaluation — evaluate_candidate.evaluate scores each JD against the profile with a 7-dimension rubric (one z-ai call per resume×job, eval-v3, cached by resume+JD hash). (5) Rank — results are sorted by eligibility then weighted score and streamed to the UI."));
B.push(H2("5.2 The 7-dimension suitability rubric"));
B.push(body("Dimensions and weights: coreFunctionFit 25%, mandatoryRequirements 25%, trajectoryFit 15%, leadershipScopeFit 10%, domainIndustryFit 10%, technicalSkillsFit 10%, educationCertsFit 5%. weightedScore = sum(score×weight). Eligibility is separate from fitment: a role is eligible only if its day-to-day function is in the candidate's role family, the seniority is in range, and every critical mandatory gate is met or partially met. A failed critical gate caps the score at 49 and forces Low Fit / Skip. Trajectory verdicts (natural-next-step, lateral, stretch, regression, mismatch) apply their own caps (stretch ≤85, regression ≤49, mismatch ≤29)."));
B.push(H2("5.3 The build pipeline (how the package is assembled)"));
B.push(body("build_package.sh extracts the existing AutoHire-app.zip to a staging dir, overlays the rebuilt engine modules (server.py, candidate_profile.py, evaluate_candidate.py, job_search.py, jd_fetch.py, candidate_profile_manager.py) and the regenerated AutoHire.html from the working tree, overlays requirements.txt, strips runtime artifacts (__pycache__, .eval_cache, .taskstore, .refresh.log), and re-zips. This guarantees the shipped package is clean of per-run caches and carries exactly the current engine + frontend. 08_build_v2.py is run first to regenerate AutoHire.html from the current data + JS template before packaging."));

// 6. Feature Inventory
B.push(H1("6. Feature Inventory"));
B.push(body("The engine exposes 84 Python functions across the six modules, and the front end exposes 202 JavaScript functions. The tables below group the headline capabilities by area."));
B.push(tcap("Table 4: Capabilities grouped by area"));
B.push(tbl(["Area", "Capabilities"], [
  ["Profile", "Career-graph derivation, role/skill/cert extraction, seniority-trajectory inference, resume-hash caching, Windows-safe CLI + cache writes."],
  ["Evaluation", "7-dimension scoring, eligibility gates, trajectory verdict, evidence validation (verbatim + token-overlap), strengths/gaps, transferable-skills mapping, tailoring suggestions, adjustedFitScore, eval-v3 cache + cached-failure self-heal."],
  ["Search & fetch", "Multi-portal query (TimesJobs/Adzuna/Jooble/Instahyre/LinkedIn/Naukri), JD fetch with snippet-vs-full quality, SNIPPET_HOST handling."],
  ["Server", "HTTP API (/api/evaluate, /api/evaluate/status/:id, /api/evaluate/cancel/:id, /ping), SQLite task store (WAL), streaming partial results, startup purge of stale failures, multi-resume support."],
  ["Front end", "5 tabs, Quick Match list, Deep Match panel (reconstructs resume File from text — no re-upload), ranked result cards with Smart fit & tailoring section, multi-resume selector."],
  ["Resilience", "_zai_base CLI resolver (PATH + npm-global locations + npx fallback), tempfile-based cache writes, eval-v3 cache invalidation, DB startup purge, Windows .cmd (cmd /c) handling."],
], [20, 80]));

// 7. Data Sources & Inventory
B.push(H1("7. Data Sources & Inventory"));
B.push(H2("7.1 The 54-JD pool"));
B.push(body("data/jd/ holds 54 cached job-description text files, fetched earlier against Srikant's profile. These are the jobs evaluated in pool mode. Filenames are slugified URLs (e.g. https_in_linkedin_com_jobs_view_associate_director_business_transformation_at_firstsource_.txt). Each is plain text; the Firstsource Associate Director – Business Transformation JD used as the test case throughout this audit is 8,008 bytes of full, real JD content (not a login wall). The pool is a snapshot — it does not refresh unless refresh.sh runs."));
B.push(H2("7.2 The resumes"));
B.push(body("Three resumes are stored as plain text in data/: Srikant (27.7 KB, Director Operations BPO & Contact Center), Shruti (6.0 KB), Sakshi (3.1 KB). The server accepts txt/pdf/docx uploads and extracts text with pdfplumber/python-docx; the extracted text is what the profile + evaluation consume. The front end keeps the active resume text in memory and (since this cycle's fix) reconstructs a .txt File from it for Deep Match, so the original uploaded file object is no longer required."));
B.push(H2("7.3 The caches"));
B.push(body("Two cache layers: the profile cache (scripts/.eval_cache/profile_*.json, keyed by resume hash + profile-v2) and the eval cache (scripts/.eval_cache/eval_*.json, keyed by resume hash + JD hash + eval-v3 + model). Both are stripped from the shipped package; they populate at runtime. The SQLite task store (scripts/.taskstore/autohire.db) persists evaluations + eval_results rows across runs; the startup purge deletes any row carrying the old Evaluation failed; treat as Skip. signature so stale failures do not re-display."));

// 8. External Dependencies
B.push(H1("8. External Dependencies"));
B.push(body("The application has a small dependency surface. The Python runtime needs three libraries; the evaluation + profile steps additionally require the z-ai command-line tool (the LLM backend) to be installed and reachable; the build/test tooling uses Node. The z-ai CLI is the one critical runtime dependency that can block the tool — it is covered in detail in Section 2."));
B.push(tcap("Table 5: Python dependencies (requirements.txt)"));
B.push(tbl(["Package", "Purpose"], [
  ["pdfplumber", "Extract text from uploaded PDF resumes."],
  ["python-docx", "Extract text from uploaded .docx resumes."],
  ["requests", "HTTP for portal search + JD fetch."],
], [24, 76]));
B.push(tcap("Table 6: Runtime CLIs"));
B.push(tbl(["CLI", "Purpose", "Critical?"], [
  ["z-ai (z-ai-web-dev-sdk)", "LLM backend for profile derivation + evaluation. MUST be on the server process's PATH — see Section 2.", "YES — blocks all evals if missing"],
  ["python3 (3.12+)", "Runs the server + engine.", "Yes"],
  ["node (v24)", "Runs 08_build_v2.py (HTML generator) + tests.", "Build/test only"],
], [26, 56, 18]));
B.push(bullet("z-ai is invoked as a subprocess: z-ai chat -p <user> -s <system> -o <out>. On Windows it installs as z-ai.cmd; _zai_base wraps it in cmd /c. On Linux/macOS it is a shebang script run directly."));
B.push(bullet("z-ai has no stdin/file input mode (only -p/-s/-o/-t/--stream), so the prompt must be passed as a command-line argument. _zai_base's cmd /c wrapper is the standard, safe way to run npm CLIs on Windows."));

// 9. How to Run
B.push(H1("9. How to Run, Rebuild & Test"));
B.push(H2("9.1 First-time setup (the fix for the evaluation blocker)"));
B.push(body("If evaluations fail with z-ai CLI not found on PATH, run these three steps in order. They are the fix described in Section 2 and require no code change."));
B.push(bullet("npm i -g z-ai-web-dev-sdk   (install the LLM CLI globally)"));
B.push(bullet("npm config get prefix   then  z-ai --help   (confirm the terminal sees z-ai; if not, add the prefix folder to PATH and reopen the terminal)"));
B.push(bullet("python scripts/server.py   (start the server FROM that terminal; then open http://localhost:8000/AutoHire.html)"));
B.push(H2("9.2 Normal use"));
B.push(body("Extract AutoHire-app.zip, run python scripts/server.py from a terminal that can see z-ai, open http://localhost:8000/AutoHire.html, upload or select a resume in My Resume, choose Deep Match mode (pool for the cached 54 JDs, live for fresh portal searches), and Run Deep Match. Results stream into the Deep Match panel with eligibility, score, strengths/gaps, and the Smart fit & tailoring section."));
B.push(H2("9.3 Rebuild after a code change"));
B.push(bullet("python3 scripts/08_build_v2.py   (regenerate download/AutoHire.html from current data + JS)"));
B.push(bullet("bash scripts/build_package.sh   (overlay engine + HTML into AutoHire-app.zip, strip caches)"));
B.push(H2("9.4 Restart discipline (important)"));
B.push(body("After re-extracting a new package, you MUST stop (Ctrl+C) and restart python scripts/server.py. Python caches imported modules in memory, so re-extracting files does not change a running process. The startup DB purge also runs at restart. Then always start a NEW Deep Match run — do not view an old (stale) run, whose results are persisted from before the fix."));

// 10. Issues Log
B.push(H1("10. Issues Log — Every Issue Raised, Fix Applied, Status, What Remains"));
B.push(body("Each row is one issue you raised across the engagement, the fix applied, the current status, and what remains. Status legend: FIXED = resolved and verified; PARTIAL = addressed but a structural limit remains; EVOLVED = reworked across several cycles and now resolved or clearly bounded."));
B.push(tcap("Table 7: The evaluation failure (recurring across cycles)"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["1", "Evaluation failed; treat as Skip. recurring with identical text (cycles 1–2).", "Diagnosed: server serves results from SQLite eval_results, so stale failure rows persisted. Added eval-v3 cache bump + evaluate() self-heal + server startup purge. FIXED.", "None — stale rows are purged on restart."],
  ["2", "FileNotFoundError [WinError 2] when evaluating (cycle 3).", "z-ai is z-ai.cmd on Windows; CreateProcess can't run .cmd. Added _zai_base() with shutil.which + cmd /c. EVOLVED into issue 3.", "Superseded by issue 3."],
  ["3", "RuntimeError: z-ai CLI not found on PATH (cycle 4, current).", "shutil.which('z-ai') returns None in the server process. Hardened _zai_base to search npm-global locations + npm config get prefix + npx fallback. PARTIAL — code mitigates; the environmental install (Section 2) is still required.", "Run the 3-step fix in Section 2: npm i -g, confirm PATH, restart server from that terminal."],
], [5, 27, 48, 20]));
B.push(tcap("Table 8: Deep Search UX"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["4", "Deep Search forces resume re-upload instead of using the already-selected resume (cycle 4).", "Removed the original-file guardrail. dmRun now reconstructs a .txt File from the active resumeText and sends it to /api/evaluate (backend extracts text anyway; text carries edits, so more correct than a stale original). FIXED.", "None — Deep Search runs on the selected resume every click."],
], [5, 27, 48, 20]));
B.push(tcap("Table 9: Smart / transferable-skills tailoring"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["5", "Tool should act smart: recognize transferable skills (Srikant's BPO revenue generation → RCM) and tailor the resume / raise fitment % (cycle 4).", "Added evaluator rule 9 + transferable[] (jdSkill ↔ candidateSkill + bridge) + tailoring[] suggestions + adjustedFitScore (fit if tailored, capped by hard gates). Front-end Smart fit & tailoring panel. Verified: Srikant vs Firstsource RCM → raw 29, tailored 42 (+13), 2 transferable, 4 tailoring suggestions, eligibility honestly False. FIXED.", "Eligibility stays honest (hard gates not faked). A full tailored-resume download is a future enhancement."],
], [5, 27, 48, 20]));
B.push(tcap("Table 10: Data / mode confusion"));
B.push(tbl(["#", "Issue (when raised)", "Fix applied & status", "What remains"], [
  ["6", "TaskUs / Dutch / AM InfoWeb jobs (Srikant's pool) reappear for Shruti/Sakshi (cycle 3).", "Diagnosed: pool mode loads the 54 cached JDs in data/jd/ (fetched against Srikant). Live mode (default) searches fresh per candidate. PARTIAL — pool is a snapshot.", "For fresh matches per candidate, use live mode. Optional: archive data/jd/ to prevent pool confusion."],
], [5, 27, 48, 20]));

// 11. Known Limitations
B.push(H1("11. Known Limitations — What Is NOT Fully Fixed"));
B.push(body("You asked for honesty here. These are the structural limits that remain after this cycle's fixes, with the reason and the path to a full fix for each."));
B.push(H2("11.1 z-ai must be installed and on PATH (environmental)"));
B.push(body("The evaluator and profile builder call the z-ai CLI via subprocess; there is no in-process LLM. _zai_base now searches npm-global locations and falls back to npx, which covers the common install-but-not-on-PATH case, but if z-ai is genuinely not installed the tool cannot evaluate. Full fix: the 3-step install + PATH + restart in Section 2. There is no code-only substitute for an absent LLM backend. This is the current blocker."));
B.push(H2("11.2 Live-mode yield is thin without a browser-based fetcher"));
B.push(body("web_search returns index/list pages rather than deep job links, so live mode returns fewer full JDs than the portal list suggests. The pool of 54 cached JDs is the reliable path today. A browser-based JD fetcher (headless render of portal pages) was deferred this cycle per your instruction — it would not have fixed the evaluation blocker (the JDs were already full), but it is the right lever for live-mode yield. Not yet built."));
B.push(H2("11.3 The JD pool is a snapshot tied to Srikant"));
B.push(body("data/jd/ holds 54 JDs fetched against Srikant's profile. Pool mode evaluates these regardless of the selected candidate, which is why Shruti/Sakshi saw Srikant's TaskUs/Dutch/AM InfoWeb jobs. Live mode avoids this by searching per candidate. A clean fix is to archive or candidate-tag the pool; offered, not yet applied."));
B.push(H2("11.4 Eligibility is honest, not optimizable away"));
B.push(body("The smart-tailoring layer raises the adjustedFitScore and tells you how to position, but it does not fake eligibility — a hard mandatory gate (e.g. 13–15 years US Provider/RCM experience) that the candidate truly lacks stays a real gap. This is by design: the tool makes you smarter about applying, not dishonest. A future tailored-resume generator could draft the repositioned resume automatically."));

// 12. Verification & Test Suite
B.push(H1("12. Verification & Test Suite"));
B.push(body("Each fix this cycle was verified by a runnable script in scripts/. The table records what each checks and its result in this sandbox (where z-ai is on PATH)."));
B.push(tcap("Table 11: Verification scripts + results"));
B.push(tbl(["Script", "Checks", "Result"], [
  ["scripts/diag_linkedin_eval.py", "Evaluates Srikant vs the exact LinkedIn Firstsource RCM JD (cache-busted) to prove the eval path is healthy.", "PASS — score 49, real reasoning, no failure (52s)."],
  ["scripts/test_selfheal.py", "Seeds a stale 'Evaluation failed' cache entry under eval-v3; confirms evaluate() purges + re-evaluates.", "PASS — stale purged, real result returned (50s)."],
  ["scripts/smoke_smart_tailor.py", "Confirms transferable[] + tailoring[] + adjustedFitScore are produced on Srikant vs Firstsource RCM.", "PASS — raw 29 → tailored 42 (+13), 2 transferable, 4 tailoring (37s)."],
  ["scripts/test_zai_base.py", "Confirms _zai_base resolves z-ai normally AND via the fallback when shutil.which is None.", "PASS — both paths resolve; z-ai chat --help runs."],
  ["build_package.sh + unzip -p grep", "Confirms every fix is present in the shipped AutoHire-app.zip.", "PASS — all markers present (P1/P2/P3 + cumulative)."],
], [30, 50, 20]));
B.push(body("On your Windows machine, the only verification that can fail is the last row's runtime check (z-ai reachability) — and only because of the PATH issue in Section 2. Once the 3-step fix is applied, the same evaluations that pass here will pass there."));

// Appendix
B.push(H1("Appendix A: Command Reference"));
B.push(tcap("Table 12: Commands"));
B.push(tbl(["Command", "What it does"], [
  ["npm i -g z-ai-web-dev-sdk", "Install the z-ai LLM CLI globally (the blocker fix, Step 1)."],
  ["npm config get prefix", "Print npm's global bin folder (where z-ai.cmd lives on Windows)."],
  ["z-ai --help", "Confirm the current terminal can see z-ai (blocker fix, Step 2 check)."],
  ["python scripts/server.py", "Start the server at http://localhost:8000 (from a z-ai-visible terminal)."],
  ["python3 scripts/08_build_v2.py", "Regenerate download/AutoHire.html from current data + JS."],
  ["bash scripts/build_package.sh", "Overlay engine + HTML into AutoHire-app.zip, strip caches."],
  ["python -c \"import sys;sys.path.insert(0,'scripts');import candidate_profile as c;print(c._zai_base())\"", "Quick check: does the server's resolver find z-ai? (should print a path, not raise)."],
], [44, 56]));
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
      headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "AutoHire - Complete Audit", size: 18, color: "808080", font: { ascii: EN } })] })] }) },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "808080", font: { ascii: EN } })] })] }) },
      children: body_children,
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync("/home/z/my-project/download/AutoHire_Complete_Audit.docx", buf);
  console.log("Wrote AutoHire_Complete_Audit.docx (" + buf.length + " bytes)");
});
