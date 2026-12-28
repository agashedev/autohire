// Unit test for the tailored-resume fix. Extracts the REAL function sources from
// the built AutoHire.html (so we test what ships, not a copy), evals them in a
// sandbox with a resume + the WNS job, and asserts:
//  - parseResume extracts the name (not "Your Name") and parses experience into roles
//  - clientTailorResume produces a clean ~2-page resume (no raw dump, <=4 bullets/role)
//  - tailorChanges returns a non-empty, sensible changes list
// Run: node scripts/test_tailor.js
"use strict";
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const ROOT = "/home/z/my-project";
const html = fs.readFileSync(path.join(ROOT, "download/AutoHire.html"), "utf8");

// --- extract the largest <script> block (the app code) ---
const blocks = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
const app = blocks.reduce((a, b) => (b.length > a.length ? b : a), "");

// --- brace-balanced extractor: pull a top-level decl/function by anchor ---
function extract(fromIdx) {
  let i = app.indexOf("{", fromIdx);
  if (i < 0) return null;
  let depth = 0, start = i;
  for (; i < app.length; i++) {
    const c = app[i];
    if (c === "{") depth++;
    else if (c === "}") { depth--; if (depth === 0) return app.slice(start, i + 1); }
  }
  return null;
}
function extractFn(name) {
  const re = new RegExp("function\\s+" + name + "\\s*\\(", "");
  const m = app.match(re);
  if (!m) return null;
  const braceStart = app.indexOf("{", m.index + m[0].length);
  const body = extract(braceStart); // includes braces
  // slice from "function name" up to (not including) "{" = "function name(params)"
  return app.slice(m.index, braceStart) + body;
}
function extractConst(name) {
  const re = new RegExp("(?:const|let|var)\\s+" + name + "\\s*=", "");
  const m = app.match(re);
  if (!m) return null;
  return `${name} = ${extract(m.index + m[0].length)}`;
}

const SRC = [
  extractConst("SKILLS"),
  extractFn("detectResumeName"),
  extractFn("hasKw"),
  extractFn("extractJobTerms"),
  extractFn("cleanTitle"),
  extractFn("orderBulletsForJD"),
  extractFn("parseResume"),
  extractFn("clientTailorResume"),
  extractFn("tailorChanges"),
].filter(Boolean).join("\n");

// --- resume text + WNS job ---
const resumeText = fs.readFileSync(path.join(ROOT, "data/resume_srikant.txt"), "utf8");
const jobs = JSON.parse(fs.readFileSync(path.join(ROOT, "data/ranked_jobs.json"), "utf8"));
const wns = jobs.find(j => /wns/i.test(j.company || ""));
if (!wns) throw new Error("WNS job not found");

// --- sandbox ---
const ctx = { resumeText, console, JOBS: jobs };
vm.createContext(ctx);
vm.runInContext(SRC + "\n;globalThis.resumeText = resumeText;", ctx);

const P = vm.runInContext("parseResume(resumeText)", ctx);
const tailored = vm.runInContext("clientTailorResume(JOBS.find(j=>/wns/i.test(j.company||'')))", ctx);
const changes = vm.runInContext("tailorChanges(JOBS.find(j=>/wns/i.test(j.company||'')))", ctx);

// --- assertions / report ---
let pass = 0, fail = 0;
function check(label, cond, detail) {
  console.log(`${cond ? "PASS" : "FAIL"}  ${label}${detail ? "  — " + detail : ""}`);
  cond ? pass++ : fail++;
}

console.log("\n=== parseResume ===");
console.log("name:", JSON.stringify(P.name));
console.log("summary chars:", (P.summary || "").length);
console.log("skills count:", P.skills.length);
console.log("experience roles:", P.experience.length);
P.experience.forEach((e, i) => console.log(`  [${i}] ${e.position} @ ${e.company} (${e.dates}) — ${e.bullets.length} bullets`));

check("name extracted (not 'Your Name')", P.name && P.name !== "Your Name", `got '${P.name}'`);
check("experience parsed into >=3 roles", P.experience.length >= 3, `${P.experience.length} roles`);
check("at least one role has bullets", P.experience.some(e => e.bullets.length > 0));

console.log("\n=== clientTailorResume (WNS) ===");
console.log("tailored chars:", tailored.length, "(~" + Math.ceil(tailored.length / 1800) + " pages)");
console.log("--- first 600 chars ---");
console.log(tailored.slice(0, 600));

check("no raw-dump placeholder text", !/smartFormatResume|your experience details/.test(tailored));
check("no 'Your Name' header", !/^### NAME & HEADER\nYour Name\b/m.test(tailored));
check("has targeted PROFESSIONAL SUMMARY", /PROFESSIONAL SUMMARY \(targeted for/.test(tailored));
check("name appears in header", new RegExp("NAME & HEADER\\n" + (P.name || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).test(tailored));

// count bullets per role in the tailored output (between **role** lines)
const roleBlocks = tailored.split(/\n\*\*[^*]+\*\*/).slice(1);
const maxBullets = Math.max(0, ...roleBlocks.map(b => (b.match(/^\- /gm) || []).length));
check("<=4 bullets per role", maxBullets <= 4, `max ${maxBullets}`);
check("output is ~2 pages (not 6)", tailored.length < 9000, `${tailored.length} chars`);

console.log("\n=== tailorChanges (WNS) ===");
changes.forEach((c, i) => console.log(`  ${i + 1}. ${c.t}: ${c.d.slice(0, 110)}...`));
check("changes list non-empty", changes.length >= 3, `${changes.length} changes`);
check("changes include Summary", changes.some(c => c.t === "Summary"));
check("changes include Experience bullets", changes.some(c => c.t === "Experience bullets"));

console.log(`\n=== RESULT: ${pass} passed, ${fail} failed ===`);
process.exit(fail ? 1 : 0);
