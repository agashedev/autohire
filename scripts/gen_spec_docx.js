// Generate the frozen-spec .docx (Phase 0 + Phase 1 status) for review.
// Cover: R1 (Pure Paragraph Left) + DS-1 palette. Body: English, Profile A.
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, PageNumber, AlignmentType, HeadingLevel, WidthType,
  BorderStyle, ShadingType, TableLayoutType,
} = require("docx");
const fs = require("fs");
const ROOT = "/home/z/my-project";
const OUT = ROOT + "/download/AutoHire_Automated_Search_Spec.docx";

const DS1 = { bg:"0B1C2C", titleColor:"FFFFFF", subtitleColor:"B0B8C0", metaColor:"90989F", accent:"529286", footerColor:"687078" };
const BODY = { primary:"101820", body:"000000", accent:"529286", surface:"E8ECEB", muted:"506070" };
const c = h => h.replace("#","");
const NB = { style:BorderStyle.NONE, size:0, color:"FFFFFF" };
const noBorders = { top:NB, bottom:NB, left:NB, right:NB };
const allNoBorders = { top:NB, bottom:NB, left:NB, right:NB, insideHorizontal:NB, insideVertical:NB };
const FONT = { ascii:"Times New Roman" };

// cover helpers (R1) — same as gen_shruti_report.js
function splitTitleLines(title, cpl){ if(title.length<=cpl) return [title]; const brk=new Set([..." -—–·/_"]); const lines=[]; let rem=title;
  while(rem.length>cpl){ let at=-1; for(let i=cpl;i>=Math.floor(cpl*0.6);i--){ if(i<rem.length && brk.has(rem[i-1])){at=i;break;} } if(at===-1)at=cpl; lines.push(rem.slice(0,at).trim()); rem=rem.slice(at).trim(); }
  if(rem)lines.push(rem); if(lines.length>1 && lines[lines.length-1].length<=2){const l=lines.pop();lines[lines.length-1]+=" "+l;} return lines; }
function calcTitleLayout(title,maxW,pref=36,min=22){ const cpl=pt=>Math.floor(maxW/(pt*11)); let pt=pref,lines; while(pt>=min){ const c=cpl(pt); if(c<4){pt-=2;continue;} lines=splitTitleLines(title,c); if(lines.length<=3)break; pt-=2; } if(!lines||lines.length>3){lines=splitTitleLines(title,cpl(min));pt=min;} return {titlePt:pt,titleLines:lines}; }
function calcCoverSpacing(p){ const {titleLineCount=1,titlePt=36,hasSubtitle=false,hasEnglishLabel=false,metaLineCount=0,fixedHeight=400,pageHeight=16838}=p; const usable=pageHeight-1200; const titleH=titleLineCount*(titlePt*23+200); const subH=hasSubtitle?(12*23+600):0; const labH=hasEnglishLabel?(9*23+600):0; const metaH=metaLineCount*(10*23+100); const content=titleH+subH+labH+metaH+fixedHeight+900; const rem=Math.max(usable-content,400); return {topSpacing:Math.max(Math.floor(rem*0.45),400),bottomSpacing:Math.max(Math.floor(rem*0.45),800)}; }
function buildCoverR1(cfg){ const P=cfg.palette; const padL=1200,padR=800; const availW=11906-padL-padR-300; const {titlePt,titleLines}=calcTitleLayout(cfg.title,availW,36,22); const titleSize=titlePt*2; const sp=calcCoverSpacing({titleLineCount:titleLines.length,titlePt,hasSubtitle:!!cfg.subtitle,hasEnglishLabel:!!cfg.englishLabel,metaLineCount:(cfg.metaLines||[]).length});
  const ch=[]; ch.push(new Paragraph({spacing:{before:sp.topSpacing}}));
  if(cfg.englishLabel) ch.push(new Paragraph({indent:{left:padL,right:padR},spacing:{after:500},border:{bottom:{style:BorderStyle.SINGLE,size:6,color:P.accent,space:8}},children:[new TextRun({text:cfg.englishLabel,size:18,color:P.accent,font:{ascii:"Arial"},characterSpacing:40})]}));
  for(let i=0;i<titleLines.length;i++) ch.push(new Paragraph({indent:{left:padL},spacing:{after:i<titleLines.length-1?100:300,line:Math.ceil(titlePt*23),lineRule:"atLeast"},children:[new TextRun({text:titleLines[i],size:titleSize,bold:true,color:P.titleColor,font:{ascii:"Arial"}})]}));
  if(cfg.subtitle) ch.push(new Paragraph({indent:{left:padL},spacing:{after:800},children:[new TextRun({text:cfg.subtitle,size:24,color:P.subtitleColor,font:{ascii:"Arial"}})]}));
  for(const line of (cfg.metaLines||[])) ch.push(new Paragraph({indent:{left:padL+200},spacing:{after:80},border:{left:{style:BorderStyle.SINGLE,size:8,color:P.accent,space:12}},children:[new TextRun({text:line,size:22,color:P.metaColor,font:{ascii:"Arial"}})]}));
  ch.push(new Paragraph({spacing:{before:sp.bottomSpacing}}));
  ch.push(new Paragraph({indent:{left:padL,right:padR},border:{top:{style:BorderStyle.SINGLE,size:2,color:P.accent,space:8}},spacing:{before:200},children:[new TextRun({text:cfg.footerLeft||"",size:16,color:P.footerColor,font:{ascii:"Arial"}}),new TextRun({text:"                                        "}),new TextRun({text:cfg.footerRight||"",size:16,color:P.footerColor,font:{ascii:"Arial"}})]}));
  return [new Table({width:{size:100,type:WidthType.PERCENTAGE},layout:TableLayoutType.FIXED,borders:allNoBorders,rows:[new TableRow({height:{value:16838,rule:"exact"},children:[new TableCell({shading:{type:ShadingType.CLEAR,fill:P.bg},borders:noBorders,children:ch})]})]})]; }

// body helpers
const h1=t=>new Paragraph({heading:HeadingLevel.HEADING_1,spacing:{before:360,after:160,line:312},children:[new TextRun({text:t,bold:true,size:32,color:c(BODY.primary),font:FONT})]});
const h2=t=>new Paragraph({heading:HeadingLevel.HEADING_2,spacing:{before:280,after:120,line:312},children:[new TextRun({text:t,bold:true,size:28,color:c(BODY.primary),font:FONT})]});
const body=(t,o={})=>new Paragraph({alignment:AlignmentType.JUSTIFIED,spacing:{after:140,line:312},children:[new TextRun({text:t,size:24,color:c(BODY.body),font:FONT,...o})]});
const bullet=t=>new Paragraph({bullet:{level:0},spacing:{after:60,line:312},children:[new TextRun({text:t,size:24,color:c(BODY.body),font:FONT})]});
const cell=(t,o={})=>new TableCell({margins:{top:50,bottom:50,left:100,right:100},children:[new Paragraph({spacing:{after:0,line:276},children:[new TextRun({text:t,size:20,color:c(BODY.body),font:FONT,...o})]})]});
function tbl(headers, rows, widths){
  const hr=new TableRow({tableHeader:true,cantSplit:true,children:headers.map(h=>new TableCell({shading:{type:ShadingType.CLEAR,fill:BODY.accent},margins:{top:60,bottom:60,left:100,right:100},children:[new Paragraph({children:[new TextRun({text:h,bold:true,size:20,color:"FFFFFF",font:FONT})]})]}))});
  const dr=rows.map((r,i)=>new TableRow({cantSplit:true,children:r.map((v,ci)=>{const cc=cell(String(v)); cc.options=cc.options||{}; return new TableCell({shading:{type:ShadingType.CLEAR,fill:i%2===0?BODY.surface:"FFFFFF"},margins:{top:50,bottom:50,left:100,right:100},width:{size:widths[ci],type:WidthType.PERCENTAGE},children:[new Paragraph({spacing:{after:0,line:276},children:[new TextRun({text:String(v),size:20,color:c(BODY.body),font:FONT})]})]});})}));
  return new Table({width:{size:100,type:WidthType.PERCENTAGE},borders:{top:{style:BorderStyle.SINGLE,size:2,color:c(BODY.accent)},bottom:{style:BorderStyle.SINGLE,size:2,color:c(BODY.accent)},left:NB,right:NB,insideHorizontal:{style:BorderStyle.SINGLE,size:1,color:"D0D0D0"},insideVertical:NB},rows:[hr,...dr]});
}

const coverCfg = { title:"AutoHire — Automated Search Specification", subtitle:"Frozen Architecture · Phase 0 + Phase 1 Implementation", englishLabel:"ENGINEERING SPECIFICATION",
  metaLines:["Status: Approved 8.5/10 with modifications — frozen for implementation","Date: 2026-11-24","Scope: candidate-specific job search + evaluation service","Replaces: the Srikant-precomputed static HTML + the suppressed keyword-ratio yourFit"],
  footerLeft:"AutoHire", footerRight:"Confidential — Engineering Specification", palette:DS1 };

const ch = [];
ch.push(h1("1. Goal and the problem this fixes"));
ch.push(body("AutoHire today is a static page with fifty jobs precomputed at build time against Srikant's hardcoded resume. The browser cannot run the z-ai chat evaluator or the z-ai web search — they are local CLIs — so uploading any other resume triggered only the keyword-ratio fit score, which produced a misleading one-hundred-percent for the Entrata Head of Service Operations India role. That score has been suppressed by the safety fix. This specification defines the backend evaluation service that makes AutoHire search and evaluate jobs autonomously against any uploaded resume, returning honest, candidate-specific results: eligibility, suitability, mandatory gates with evidence, gaps, and confidence. No score is ever produced from keyword overlap."));
ch.push(body("Permanent principle: job relevance is not keyword matching, and resume tailoring is not candidate suitability. AutoHire must tell the truth about both."));

ch.push(h1("2. Architecture and data flow"));
ch.push(body("The browser uploads a resume to POST /api/evaluate (multipart). The server runs an asynchronous worker that extracts the resume text, derives a two-layer candidate profile, searches fresh jobs in the candidate's role family, fetches job descriptions, evaluates each against the resume, and streams partial results to SQLite. The browser polls GET /api/evaluate/status/:id and renders the ranked, candidate-specific results. The z-ai API key stays server-side; the browser never sees it. The app now runs through the companion server at localhost:8000 — file:// cannot do upload or API workflow."));

ch.push(h1("3. Components (Phase 1 status)"));
ch.push(tbl(["#","Component","Purpose","Status"], [
  ["1","candidate_profile.py","Two-layer profile extraction (deterministic facts + one LLM call for inferences)","Built + tested"],
  ["2","evaluate_candidate.py","Three-stage evaluation; templated SYSTEM prompt; server-side evidence validation","Built + tested"],
  ["3","job_search.py","Three profile-driven query groups; multi-location; dedup; source-quality tag","Built"],
  ["4","candidate_profile_manager.py","SQLite store; multiple resume versions; preferences; invalidation","Built"],
  ["5","server.py","POST /api/evaluate + GET status + cancel; SQLite task store; async worker; multipart parser","Built + loads OK"],
  ["6","AutoHire_auto.html","Responsive client: drop resume, poll, render evidence/gaps/gates/confidence","Built"],
  ["7","run_evaluation.py","CLI driver + regression harness","Built + tested"],
], [5,28,42,15]));

ch.push(h1("4. Candidate profile schema (two-layer)"));
ch.push(body("Layer 1 (deterministic) extracts facts directly readable from the resume: name, contacts, companies, roles with dates, education, certifications, technologies, stated years. No guessing. Layer 2 (one z-ai chat call) derives inferences, each confidence-tagged with evidence: role families, seniority, leadership scope, functional expertise, industry experience, search-title synonyms, mandatory qualifications the resume actually supports, career transitions, and warnings. Preferences are user-supplied and never guessed from the resume. The profile distinguishes facts from inferences so a reviewer can see what is stated versus what is interpreted."));
ch.push(body("The resume hash is HMAC-keyed for privacy — stable within a deployment, never exposing raw resume hashes in logs or public identifiers. The profile is cached by resume hash plus profile-prompt version plus model version, so improving the extraction prompt invalidates old profiles."));

ch.push(h1("5. Job-description requirements and evaluation schemas (three-stage)"));
ch.push(body("Stage 1 extracts requirements from the JD, classifying each as experience, operational, technical, preferred, location, or business, with mandatory versus preferred status, an importance level, and the exact JD excerpt. Stage 2 compares every requirement against candidate evidence using four statuses: met, partially met, not evidenced, or contradicted. Not-evidenced is not the same as failed — absence of evidence is not always evidence of absence — but for critical mandatory requirements it still blocks eligibility. Stage 3 computes eligibility separately from suitability."));
ch.push(body("Eligibility is false if any critical mandatory gate is not evidenced or contradicted. Suitability is the seven-dimension weighted score, recomputed server-side (the LLM's arithmetic is not trusted) and capped at forty-nine when ineligible. The verdict mapping is enforced server-side: Strong Match at eighty-five and above with all critical gates met, Apply at seventy-five to eighty-four, Consider at sixty to seventy-four, and Low Fit or Skip below sixty or when any critical mandatory gate fails. A failed mandatory gate cannot be hidden by a high score elsewhere."));
ch.push(body("Server-side evidence validation (non-negotiable): every gate's resume evidence is checked against the resume text by substring then token-overlap. Unverifiable evidence is flagged, the gate is forced to not-evidenced, and confidence is downgraded. The LLM cannot invent evidence."));

ch.push(h1("6. API contracts (async from day one)"));
ch.push(body("POST /api/evaluate accepts multipart form data with a resume file and optional preferences, mode, and jd_set fields. It returns an evaluation id and a status URL immediately — the work happens in a background thread. GET /api/evaluate/status/:id returns one of eight statuses (queued, extracting resume, building profile, searching jobs, fetching JDs, evaluating jobs, ranking, completed, partial, failed, cancelled), per-stage progress, jobs found and evaluated counts, and partial results appended as each job finishes. POST /api/evaluate/cancel/:id signals cancellation. State persists to SQLite so a server restart does not lose visibility. The client polls with exponential backoff capped at five seconds."));
ch.push(body("Two modes are supported for Phase 1: live mode runs a fresh profile-driven web search (slow, five to eight minutes), and pool mode evaluates a preset JD set (the first ten files in data/jd/) for fast regression testing. The pool mode lets the three-resume regression run without the latency of thirty live searches."));

ch.push(h1("7. Scoring model"));
ch.push(tbl(["Dimension","Weight"], [
  ["Functional and role relevance","20%"],["Mandatory operational experience","25%"],["Leadership and operational scope","15%"],
  ["AI, automation and technology","15%"],["Industry and business model","10%"],["Strategic transformation and shared services","10%"],["Education and certifications","5%"],
], [70,30]));
ch.push(body("Mandatory requirements are evaluated independently of the weighted score. Verdicts: Strong Match at eighty-five to one-hundred with all critical gates passed; Apply at seventy-five to eighty-four with all critical gates passed; Consider at sixty to seventy-four with limited gaps; Low Fit or Skip below sixty or when any critical mandatory gate is not evidenced or contradicted. Confidence is checked against JD completeness and evidence quality — the LLM may not self-award high confidence on a snippet."));

ch.push(h1("8. Job discovery"));
ch.push(body("The search generates three independent query groups from the profile, not one flat list: primary titles from the candidate's search-title synonyms; functional equivalents from the role families (Head of Service Delivery, Head of Shared Services, Insurance Operations Head); and industry-specific queries from the candidate's industry experience. Multiple locations are searched (from preferences or inferred geography), remote, hybrid and onsite are captured separately, duplicates are detected across portals by canonical URL, and each posting is tagged with JD source quality: full (ATS boards such as Lever, Greenhouse, Ashby), partial (LinkedIn or Naukri snippet), or none. A snippet-only job never receives a high-confidence score — it gets a provisional evaluation with confidence at most Medium."));

ch.push(h1("9. Security, privacy, and caching"));
ch.push(body("Server-side only: the z-ai API key never reaches the browser. Upload safeguards include a five-megabyte file-size limit, allowed types (PDF, DOCX, TXT), rejection of encrypted or malformed files with clear messages, detection of scanned PDFs (OCR fallback is a Phase 2 item), preservation of headings and bullets, no logging of full resume contents, deletion of temporary files after processing, and candidate data isolation. The resume hash is HMAC-keyed so stable raw hashes are never exposed in logs or public IDs."));
ch.push(body("All caches are version-aware: resume extraction by resume hash plus parser version; candidate profile by resume hash plus profile-prompt version plus model version; JD extraction by canonical URL plus content hash; candidate evaluation by resume hash plus JD hash plus evaluator version plus model version; and search results by query, location, filters, and date. Improving the scoring prompt next month invalidates every evaluation generated by the previous prompt. Cache writes are atomic, duplicate concurrent evaluation is prevented, and the cache lives outside the executable scripts directory."));

ch.push(h1("10. Non-negotiables (carried from the safety fix)"));
const NN = ["Eligibility is separate from fitment.","A title containing Director or Head is not sufficient — read the responsibilities.","Mandatory gates are checked; a failed critical gate caps the score and forces Low Fit or Skip.","Every strength cites a resume fact and a JD requirement.","Confidence is independent of fit; Low when the JD is thin.","Scoring discipline: eighty-five and above only for near-exact matches with strong evidence.","Fixed recommendation mapping enforced server-side.","Evidence validation: quoted evidence must be verifiable against the resume text; invented evidence is flagged and downgraded.","No single misleading fit percentage — always show evidence, gaps, gates, and confidence."];
NN.forEach(n=>ch.push(bullet(n)));

ch.push(h1("11. Phased plan and Phase 1 status"));
ch.push(body("Phase 0 (this document) freezes the schemas, contracts, security, and scoring rules. Phase 1 — the working end-to-end engine — is now built: all four engine modules, the async server with the SQLite task store and worker, the responsive client, and the CLI regression harness. The end-to-end test against Shruti's resume produced honest results: insurance-operations roles scored in the eligible range, BPO and shared-services roles were correctly marked ineligible with the role-family gate, every gate carried evidence that was verified against the resume, and the cross-candidate leak check passed. Phase 2 adds reliability (caching, duplicate detection, persistent jobs, retry and cancellation, partial results, failure recovery, audit logs). Phase 3 builds the multi-family raw job pool with scheduled broad discovery. Phase 4 is full dashboard integration. The existing Srikant-precomputed HTML is removed from normal candidate mode; an optional clearly-labelled Demo Mode is retained for testing."));

ch.push(h1("12. Non-negotiable regression test"));
ch.push(body("Before scaling beyond ten jobs, the same ten job descriptions are evaluated against three resumes — Srikant (twenty-one-plus years BPO and contact-center operations), Shruti (fourteen-plus years life-insurance agency development and retention), and Sakshi (eleven years general-insurance distribution quality and operations, a synthetic test fixture). The test asserts that each candidate receives a genuinely different profile, that search queries reflect the appropriate role families, that each candidate receives an independent evaluation, that mandatory gates identify real gaps, that no candidate-specific information leaks into another candidate's results, that incomplete JDs never receive misleading high-confidence scores, and that changing a resume invalidates its previous evaluations. The harness is scripts/run_evaluation.py; results are written to download/<label>_evaluation.json."));

const doc = new Document({
  styles:{default:{document:{run:{font:FONT,size:24,color:c(BODY.body)},paragraph:{spacing:{line:312}}}}},
  sections:[
    {properties:{page:{size:{width:11906,height:16838},margin:{top:0,bottom:0,left:0,right:0}}},children:buildCoverR1(coverCfg)},
    {properties:{page:{size:{width:11906,height:16838},margin:{top:1440,bottom:1440,left:1701,right:1417}}},
      headers:{default:new Header({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({text:"AutoHire — Automated Search Specification",size:18,color:"808080",font:FONT})]})]})},
      footers:{default:new Footer({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({children:[PageNumber.CURRENT],size:18,color:"808080",font:FONT})]})]})},
      children:ch},
  ],
});
Packer.toBuffer(doc).then(buf=>{fs.writeFileSync(OUT,buf);console.log("wrote",OUT,buf.length,"bytes");});
