// Generate "Fresh Job Search — Shruti Kollu" .docx report from download/shruti_fresh_job_search.json
// Cover: R1 (Pure Paragraph Left) + DS-1 palette. Body: English, Times New Roman, Profile A.
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  PageBreak, Header, Footer, PageNumber, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, TableLayoutType, ExternalHyperlink,
} = require("docx");
const fs = require("fs");

const ROOT = "/home/z/my-project";
const data = JSON.parse(fs.readFileSync(ROOT + "/download/shruti_fresh_job_search.json", "utf-8"));
const OUT = ROOT + "/download/Shruti_Kollu_Fresh_Job_Search.docx";

// ── palette ──
const DS1 = { bg: "0B1C2C", titleColor: "FFFFFF", subtitleColor: "B0B8C0", metaColor: "90989F", accent: "529286", footerColor: "687078" };
const BODY = { primary: "101820", body: "000000", accent: "529286", surface: "E8ECEB", muted: "506070" };
const c = (h) => h.replace("#", "");

// ── cover helpers (from design-system.md) ──
const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB };

function splitTitleLines(title, charsPerLine) {
  if (title.length <= charsPerLine) return [title];
  const breakAfter = new Set([..." -—–·/_"]);
  const lines = []; let rem = title;
  while (rem.length > charsPerLine) {
    let at = -1;
    for (let i = charsPerLine; i >= Math.floor(charsPerLine * 0.6); i--) { if (i < rem.length && breakAfter.has(rem[i - 1].toLowerCase())) { at = i; break; } }
    if (at === -1) at = charsPerLine;
    lines.push(rem.slice(0, at).trim()); rem = rem.slice(at).trim();
  }
  if (rem) lines.push(rem);
  if (lines.length > 1 && lines[lines.length - 1].length <= 2) { const l = lines.pop(); lines[lines.length - 1] += " " + l; }
  return lines;
}
function calcTitleLayout(title, maxWidthTwips, preferredPt = 40, minPt = 24) {
  const charsPerLine = (pt) => Math.floor(maxWidthTwips / (pt * 11)); // English ~ pt*11 twips/char
  let titlePt = preferredPt, lines;
  while (titlePt >= minPt) { const cpl = charsPerLine(titlePt); if (cpl < 4) { titlePt -= 2; continue; } lines = splitTitleLines(title, cpl); if (lines.length <= 3) break; titlePt -= 2; }
  if (!lines || lines.length > 3) { lines = splitTitleLines(title, charsPerLine(minPt)); titlePt = minPt; }
  return { titlePt, titleLines: lines };
}
function calcCoverSpacing(p) {
  const { titleLineCount = 1, titlePt = 36, hasSubtitle = false, hasEnglishLabel = false, metaLineCount = 0, fixedHeight = 400, pageHeight = 16838 } = p;
  const SAFETY = 1200, usable = pageHeight - SAFETY;
  const titleH = titleLineCount * (titlePt * 23 + 200);
  const subH = hasSubtitle ? (12 * 23 + 600) : 0;
  const labH = hasEnglishLabel ? (9 * 23 + 600) : 0;
  const metaH = metaLineCount * (10 * 23 + 100);
  const implicit = 3 * 300;
  const content = titleH + subH + labH + metaH + fixedHeight + implicit;
  const rem = Math.max(usable - content, 400);
  const FOOTER_MIN = 800;
  const rawT = Math.floor(rem * 0.45), rawB = Math.floor(rem * 0.45);
  const bottom = Math.max(rawB, FOOTER_MIN);
  const top = Math.max(rawT - Math.max(0, FOOTER_MIN - rawB), 400);
  return { topSpacing: top, bottomSpacing: bottom };
}

function buildCoverR1(config) {
  const P = config.palette;
  const padL = 1200, padR = 800;
  const availW = 11906 - padL - padR - 300;
  const { titlePt, titleLines } = calcTitleLayout(config.title, availW, 40, 24);
  const titleSize = titlePt * 2;
  const sp = calcCoverSpacing({ titleLineCount: titleLines.length, titlePt, hasSubtitle: !!config.subtitle, hasEnglishLabel: !!config.englishLabel, metaLineCount: (config.metaLines || []).length, fixedHeight: 400 });
  const accentLeft = { style: BorderStyle.SINGLE, size: 8, color: P.accent, space: 12 };
  const children = [];
  children.push(new Paragraph({ spacing: { before: sp.topSpacing } }));
  if (config.englishLabel) children.push(new Paragraph({
    indent: { left: padL, right: padR }, spacing: { after: 500 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: P.accent, space: 8 } },
    children: [new TextRun({ text: config.englishLabel, size: 18, color: P.accent, font: { ascii: "Arial" }, characterSpacing: 40 })],
  }));
  for (let i = 0; i < titleLines.length; i++) children.push(new Paragraph({
    indent: { left: padL },
    spacing: { after: i < titleLines.length - 1 ? 100 : 300, line: Math.ceil(titlePt * 23), lineRule: "atLeast" },
    children: [new TextRun({ text: titleLines[i], size: titleSize, bold: true, color: P.titleColor, font: { ascii: "Arial" } })],
  }));
  if (config.subtitle) children.push(new Paragraph({
    indent: { left: padL }, spacing: { after: 800 },
    children: [new TextRun({ text: config.subtitle, size: 24, color: P.subtitleColor, font: { ascii: "Arial" } })],
  }));
  for (const line of (config.metaLines || [])) children.push(new Paragraph({
    indent: { left: padL + 200 }, spacing: { after: 80 }, border: { left: accentLeft },
    children: [new TextRun({ text: line, size: 22, color: P.metaColor, font: { ascii: "Arial" } })],
  }));
  children.push(new Paragraph({ spacing: { before: sp.bottomSpacing } }));
  children.push(new Paragraph({
    indent: { left: padL, right: padR }, border: { top: { style: BorderStyle.SINGLE, size: 2, color: P.accent, space: 8 } }, spacing: { before: 200 },
    children: [
      new TextRun({ text: config.footerLeft || "", size: 16, color: P.footerColor, font: { ascii: "Arial" } }),
      new TextRun({ text: "                                        " }),
      new TextRun({ text: config.footerRight || "", size: 16, color: P.footerColor, font: { ascii: "Arial" } }),
    ],
  }));
  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE }, layout: TableLayoutType.FIXED, borders: allNoBorders,
    rows: [new TableRow({ height: { value: 16838, rule: "exact" },
      children: [new TableCell({ shading: { type: ShadingType.CLEAR, fill: P.bg }, borders: noBorders, children })] })],
  })];
}

// ── body helpers ──
const FONT = { ascii: "Times New Roman" };
function h1(text) { return new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 360, after: 160, line: 312 }, children: [new TextRun({ text, bold: true, size: 32, color: c(BODY.primary), font: FONT })] }); }
function h2(text) { return new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 280, after: 120, line: 312 }, children: [new TextRun({ text, bold: true, size: 28, color: c(BODY.primary), font: FONT })] }); }
function body(text, opts = {}) { return new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 140, line: 312 }, children: [new TextRun({ text, size: 24, color: c(BODY.body), font: FONT, ...opts })] }); }
function bodyRuns(runs) { return new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 140, line: 312 }, children: runs }); }
function bullet(text) { return new Paragraph({ bullet: { level: 0 }, spacing: { after: 60, line: 312 }, children: [new TextRun({ text, size: 24, color: c(BODY.body), font: FONT })] }); }
function caption(text) { return new Paragraph({ spacing: { before: 60, after: 200, line: 312 }, children: [new TextRun({ text, italics: true, size: 21, color: c(BODY.muted), font: FONT })] }); }
function cellPara(text, opts = {}) { return new Paragraph({ spacing: { after: 40, line: 276 }, children: [new TextRun({ text, size: 21, color: c(BODY.body), font: FONT, ...opts })] }); }
function safeText(s) { return String(s == null ? "" : s).replace(/\s+/g, " ").trim(); }

// re-extract company from URL slug when the stored company is a mis-extraction
function fixCompany(r) {
  const co = safeText(r.company);
  const bad = !co || /salary|linkedin|^\d/i.test(co) || co === r.host;
  if (!bad) return co;
  const m = (r.url || "").match(/at-([a-z0-9-]+)-\d{6,}/i);
  if (m) return m[1].replace(/-/g, " ").replace(/\b\w/g, x => x.toUpperCase());
  return co || "—";
}
function locationHint(r) {
  const s = (r.snippet || "") + " " + ((r.gaps || []).join(" "));
  const cities = ["Pune", "Noida", "Mumbai", "Bangalore", "Bengaluru", "Gurgaon", "Delhi", "Kolkata", "Ahmedabad", "Hyderabad", "Chennai"];
  for (const ct of cities) if (new RegExp("\\b" + ct + "\\b").test(s)) return ct;
  return "—";
}

// ── build content ──
const jobs = data.results;
const coverConfig = {
  title: "Fresh Job Search — Shruti Kollu",
  subtitle: "Honest Candidate-Specific Fitment Analysis",
  englishLabel: "CANDIDATE FITMENT REPORT",
  metaLines: [
    "Candidate: Shruti Kollu",
    "Profile: Agency Development Leader — Life Insurance — 14+ years",
    "Date: 2026-11-24",
    "Source: Live web search + z-ai chat evaluator (original, untailored resume)",
  ],
  footerLeft: "AutoHire",
  footerRight: "Confidential — Candidate-Specific Evaluation",
  palette: DS1,
};

const bodyChildren = [];

// 1. Executive Summary
bodyChildren.push(h1("1. Executive Summary"));
bodyChildren.push(body("This report presents the results of a fresh, candidate-specific job search conducted for Shruti Kollu against her original, untailored resume. The search was commissioned after an earlier AutoHire evaluation misleadingly reported a 100% fit for the Entrata Head of Service Operations India role — a 24x7 shared-services and AI-RPA position that does not correspond to her profile. That figure was a keyword-ratio artifact, not a genuine evaluation, and has since been suppressed by the AutoHire scoring-safety fix."));
bodyChildren.push(body("The fresh search instead targeted roles in Shruti's actual role family: life-insurance agency development, persistency and renewal collections, customer retention, and bancassurance operations. Eighteen targeted web-search queries were fired against live Indian job postings, and six unique postings were evaluated individually against her resume using a structured AI evaluator. The evaluator separates eligibility from fitment, requires every strength to cite a resume fact and a job requirement, applies mandatory-requirement gates, and prohibits inflated scores."));
bodyChildren.push(body("All six roles were judged eligible, with match scores between 78 and 87 and recommendations of Strong match or Apply. The strongest matches are Agency Development Manager positions that mirror her current title and her 14+ years of experience at HDFC Life, Max Life, and Pramerica Life. Each evaluation cites specific resume evidence and flags concrete gaps — location constraints, below-level compensation, and thin job descriptions. The results demonstrate the operating principle that candidate-specific evaluation must be grounded in the candidate's real profile, not in keyword overlap with an unrelated job description."));

// 2. Candidate Profile
bodyChildren.push(h1("2. Candidate Profile"));
bodyChildren.push(body("Shruti Kollu is an agency development leader with 14+ years in life-insurance operations, based in Ghaziabad in the Delhi National Capital Region. Her career spans three major Indian life insurers. At HDFC Life she is the Zonal Agency Development Manager and Transformation Leader, driving agency distribution development across multiple clusters and branches, designing large-scale recruitment campaigns, and leveraging analytics to close productivity gaps. At Max Life she was Manager — Customer Retention, leading renewal persistency and collections for the entire North Zone across Agency, Banca, and other channels and managing a 26-member team. At Pramerica Life she held Area Collection Manager and Deputy/Assistant Manager — Renewals roles covering West Bengal, the North-East, Gujarat, Madhya Pradesh, and Chhattisgarh, with team sizes of 15 and 12."));
bodyChildren.push(body("Her demonstrated strengths are agency distribution expansion, large-scale recruitment and activation campaigns, renewal persistency and premium collections, HNI customer retention, MIS and analytics with control charts, and cross-regional team management. She holds an MBA in Insurance Management and a Post-Graduate Diploma in Insurance Management from Amity University, an English Honours degree from Delhi University, and a Six Sigma Yellow Belt. She has worked on Ingenium, My Money, Bancs, CRM, and Life Asia systems, and her target geography is India — Delhi NCR, Mumbai, Bangalore, Hyderabad, Chennai, Pune, Kolkata, and Ahmedabad — with openness to remote roles."));

// 3. Methodology
bodyChildren.push(h1("3. Methodology"));
bodyChildren.push(body("The search was conducted in two stages. First, eighteen targeted web-search queries were fired against live job postings using role-family-specific terms — Agency Development Manager, Persistency Manager, Customer Retention Manager, Bancassurance Manager, Agency Distribution Head, Renewal Collection Manager, and Distribution Manager — scoped to India and to major job-board hosts including LinkedIn, Naukri, Lever, Greenhouse, Ashby, and Workday. Results were filtered to individual posting URLs, de-duplicated by URL, and the hiring company was extracted from the posting title or the URL slug."));
bodyChildren.push(body("Second, each posting was evaluated by sending the job title, the search snippet, and the full text of Shruti's untailored resume to a structured AI evaluator. The evaluator's system prompt encodes Shruti's fixed profile — function, seniority, geography, systems, and education — and enforces seven non-negotiable rules. Eligibility is decided separately from fitment and only for roles in her role family. A role-family gate rejects BPO and contact-centre voice operations, 24x7 shared services, SaaS operations, AI/RPA engineering, pure HR, and revenue-carrying agency sales roles, even when the title is Director or Head. Mandatory gates — 14+ years in life-insurance operations, agency or persistency or retention experience, and team management — are checked, and any unmet mandatory requirement is listed as a gap and caps the score. Every strength must cite both a resume fact and a job requirement. Confidence is independent of fit and is set Low when the source text is thin. Scores are disciplined, with 85 or above reserved for near-exact matches backed by strong evidence, and recommendations follow a fixed mapping: Strong match at 80 and above, Apply at 65 to 79, Consider at 50 to 64, and Skip below 50 or when ineligible. No score is produced from keyword overlap."));

// 4. Results — ranked table
bodyChildren.push(h1("4. Results — Ranked Job Matches"));
bodyChildren.push(body("Six current job postings were retrieved and evaluated. All six were judged eligible, with match scores from 78 to 87. The ranked results are summarised in Table 1 below; detailed evidence and gaps for each role follow in Section 5."));

const headerRow = new TableRow({ tableHeader: true, cantSplit: true, children: ["#", "Company", "Title", "Location", "Score", "Recommendation", "Confidence"].map(t =>
  new TableCell({ shading: { type: ShadingType.CLEAR, fill: BODY.accent }, margins: { top: 60, bottom: 60, left: 100, right: 100 }, children: [new Paragraph({ children: [new TextRun({ text: t, bold: true, size: 20, color: "FFFFFF", font: FONT })] })] })) });
const dataRows = jobs.map((r, i) => new TableRow({ cantSplit: true, children: [
  String(i + 1), fixCompany(r), safeText(r.title).slice(0, 42), locationHint(r), String(r.matchScore), safeText(r.recommendation), safeText(r.confidence),
].map((t, ci) => new TableCell({ shading: { type: ShadingType.CLEAR, fill: i % 2 === 0 ? BODY.surface : "FFFFFF" }, margins: { top: 50, bottom: 50, left: 100, right: 100 }, width: { size: [4, 22, 30, 10, 8, 16, 10][ci], type: WidthType.PERCENTAGE }, children: [cellPara(t)] })) }));
bodyChildren.push(new Paragraph({ keepNext: true, spacing: { before: 120, after: 80 }, children: [new TextRun({ text: "Table 1 — Ranked job matches for Shruti Kollu", bold: true, size: 21, color: c(BODY.primary), font: FONT })] }));
bodyChildren.push(new Table({
  width: { size: 100, type: WidthType.PERCENTAGE },
  borders: { top: { style: BorderStyle.SINGLE, size: 2, color: c(BODY.accent) }, bottom: { style: BorderStyle.SINGLE, size: 2, color: c(BODY.accent) }, left: NB, right: NB, insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: "D0D0D0" }, insideVertical: NB },
  rows: [headerRow, ...dataRows],
}));
bodyChildren.push(caption("Scores are candidate-specific, evidence-weighted, and capped by mandatory gates. Confidence is Medium because evaluations are based on the posting snippet rather than the full job description."));

// 5. Per-job detailed fitment
bodyChildren.push(h1("5. Per-Job Detailed Fitment"));
bodyChildren.push(body("Each role below is presented with its evidence-backed strengths and its gaps or unverified requirements, exactly as returned by the candidate-specific evaluator. Strengths cite a fact from Shruti's resume and a requirement from the job posting; gaps name a specific shortcoming. No score has been adjusted to remove an inconvenient gap."));

jobs.forEach((r, i) => {
  const co = fixCompany(r);
  const loc = locationHint(r);
  bodyChildren.push(h2(`5.${i + 1}  ${co} — ${safeText(r.title).slice(0, 60)}`));
  bodyChildren.push(bodyRuns([
    new TextRun({ text: "Role family: ", bold: true, size: 24, color: c(BODY.primary), font: FONT }),
    new TextRun({ text: safeText(r.roleFamilyActual), size: 24, color: c(BODY.body), font: FONT }),
    new TextRun({ text: "   |   Match score: ", bold: true, size: 24, color: c(BODY.primary), font: FONT }),
    new TextRun({ text: `${r.matchScore}/100`, bold: true, size: 24, color: c(BODY.accent), font: FONT }),
    new TextRun({ text: `   |   Recommendation: ${safeText(r.recommendation)}`, size: 24, color: c(BODY.body), font: FONT }),
    new TextRun({ text: `   |   Location hint: ${loc}`, size: 24, color: c(BODY.body), font: FONT }),
  ]));
  // strengths | gaps table
  const strengths = (r.strengths || []).map(s => safeText(s));
  const gaps = (r.gaps || []).map(s => safeText(s));
  const maxRows = Math.max(strengths.length, gaps.length, 1);
  const rows = [];
  rows.push(new TableRow({ tableHeader: true, cantSplit: true, children: [
    new TableCell({ shading: { type: ShadingType.CLEAR, fill: BODY.surface }, margins: { top: 60, bottom: 60, left: 120, right: 120 }, width: { size: 55, type: WidthType.PERCENTAGE }, children: [new Paragraph({ children: [new TextRun({ text: "Evidence-backed strengths", bold: true, size: 21, color: c(BODY.primary), font: FONT })] })] }),
    new TableCell({ shading: { type: ShadingType.CLEAR, fill: BODY.surface }, margins: { top: 60, bottom: 60, left: 120, right: 120 }, width: { size: 45, type: WidthType.PERCENTAGE }, children: [new Paragraph({ children: [new TextRun({ text: "Gaps / unverified", bold: true, size: 21, color: c(BODY.primary), font: FONT })] })] }),
  ] }));
  for (let k = 0; k < maxRows; k++) {
    rows.push(new TableRow({ cantSplit: true, children: [
      new TableCell({ margins: { top: 50, bottom: 50, left: 120, right: 120 }, width: { size: 55, type: WidthType.PERCENTAGE }, children: [cellPara(strengths[k] ? "• " + strengths[k] : "")] }),
      new TableCell({ margins: { top: 50, bottom: 50, left: 120, right: 120 }, width: { size: 45, type: WidthType.PERCENTAGE }, children: [cellPara(gaps[k] ? "• " + gaps[k] : "")] }),
    ] }));
  }
  bodyChildren.push(new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: { top: { style: BorderStyle.SINGLE, size: 2, color: c(BODY.accent) }, bottom: { style: BorderStyle.SINGLE, size: 2, color: c(BODY.accent) }, left: NB, right: NB, insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: "D0D0D0" }, insideVertical: NB },
    rows,
  }));
  bodyChildren.push(bodyRuns([new TextRun({ text: "Summary: ", bold: true, size: 24, color: c(BODY.primary), font: FONT }), new TextRun({ text: safeText(r.summary), size: 24, color: c(BODY.body), font: FONT })]));
  bodyChildren.push(new Paragraph({ spacing: { after: 200, line: 312 }, children: [
    new TextRun({ text: "Posting: ", size: 21, color: c(BODY.muted), font: FONT }),
    new ExternalHyperlink({ link: r.url, children: [new TextRun({ text: r.url, size: 21, color: "1A5276", font: FONT, underline: {} })] }),
  ]}));
});

// 6. Contrast with the Entrata case
bodyChildren.push(h1("6. Contrast with the Entrata Case"));
bodyChildren.push(body("For comparison, the Entrata Head of Service Operations India role — the job previously shown to Shruti as a 100% match — was re-checked using the mandatory-requirement gates introduced by the AutoHire scoring-safety fix. Against Shruti's resume, only one of the eight mandatory requirements is evidenced: Lean/Six Sigma, via her Yellow Belt. The critical requirements are not evidenced: 15+ years of operations, shared-services, or BPO (she has 14+ years in life insurance); 24x7 voice, data-entry, and document-processing operations; production AI or RPA deployment with measurable gains; SaaS operations; shared-services transition to lower-cost locations; the Pune operating environment; and the specific AI platforms named in the Entrata job description (UiPath, Kore.ai, Agentforce, and Document AI)."));
bodyChildren.push(body("The earlier 100% figure was a keyword-ratio artifact. The old client-side evaluator counted generic terms such as operations and AI, extracted from AI-generated match prose rather than from the actual job description, treated them as equivalent to specialist requirements such as 24x7 document processing, did not distinguish mandatory from preferred criteria, and divided by a small denominator — producing 100% from a misleading keyword overlap. The fresh search above, by contrast, restricts candidate roles to Shruti's actual function and cites concrete resume evidence for each strength, so the scores reflect genuine fit rather than keyword coincidence. The same candidate who scored 1 of 8 on the Entrata mandatory gates scores 78 to 87 on Agency Development Manager roles in her own function — which is the honest outcome."));

// 7. Limitations + next steps
bodyChildren.push(h1("7. Limitations and Next Steps"));
bodyChildren.push(body("Three limitations should be noted. First, the evaluations are based on the job-posting snippet returned by web search, not on the full job description. Where the snippet is thin, the evaluator sets confidence to Medium and declines to inflate the score. Fetching the complete job description for each posting — which LinkedIn and Naukri often block for automated retrieval — would strengthen the evidence and could move confidence to High for the strongest matches."));
bodyChildren.push(body("Second, the mandatory gates for roles other than Entrata are not yet encoded in a per-job registry. The evaluator applies them through its system prompt, which is effective for a one-off search but is not auditable in the way the Entrata gate registry now is. Building a per-job mandatory-criteria map for recurring role families — agency development, persistency, retention, bancassurance — would make the checks repeatable and inspectable."));
bodyChildren.push(body("Third, this evaluation runs through the same z-ai chat evaluator that AutoHire's build-time pipeline uses, but pointed at Shruti's resume and a Shruti-specific system prompt instead of the hardcoded Srikant profile. Making this a permanent, browser-triggered, candidate-specific evaluation service — with resume-hash invalidation, evidence-string validation against the uploaded resume text, and the weighted dimension model — is the next development milestone for the tool. Despite these limitations, the results here are honest: every strength is traceable to a resume fact, every gap is named, and no score is fabricated from keyword overlap."));

// ── assemble document ──
const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: 24, color: c(BODY.body) }, paragraph: { spacing: { line: 312 } } } } },
  sections: [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 0, bottom: 0, left: 0, right: 0 } } }, children: buildCoverR1(coverConfig) },
    {
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1701, right: 1417 } } },
      headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Fresh Job Search — Shruti Kollu", size: 18, color: "808080", font: FONT })] })] }) },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "808080", font: FONT })] })] }) },
      children: bodyChildren,
    },
  ],
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(OUT, buf); console.log("wrote", OUT, buf.length, "bytes"); });
