#!/usr/bin/env python3
# Injects the scoring-safety patch into scripts/08_build_v2.py (idempotent, before init()).
# - Overrides yourFit/userFitExplain/genieSayFit so NO keyword-ratio percentage is shown
#   as a fit score (returns null / "not evaluated" unless a validated candidate-specific
#   evaluation is attached).
# - Adds getCandidateJobEvaluation keyed by candidateId + resumeHash + jobUrl (a resume
#   change changes the hash -> no stale evaluation is returned).
# - Adds setCandidateContext (candidate id from name + resume-version hash) + resumeHash.
# - Adds MANDATORY_GATES for the Entrata Head of Service Operations India role +
#   checkMandatoryGates (evidence status per criterion, no score).
# - Defines CANDIDATE_FIT_NOTICE for the upload-success message.
# The patch text is inserted verbatim into a Python raw string.
import re, pathlib
from pathlib import Path

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = ROOT / "scripts/scoring_safety_patch.js"
BUILDER = ROOT / "scripts/08_build_v2.py"

SAFETY = r'''// === SCORING SAFETY PATCH (v16) ===
// Candidate-specific fitment: do NOT show a keyword-ratio percentage as a fit score.
// A score appears only when a validated candidate-specific evaluation is attached.
const CANDIDATE_FIT_NOTICE = 'Resume uploaded. Your resume has been parsed, but candidate-specific fitment has not yet been evaluated. The reference-profile AI score is not your score.';

// Stable hash of the resume text (invalidates the evaluation when the resume changes)
function resumeHash(text){
  const s = String(text || "");
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0;
  return (h >>> 0).toString(36);
}

// Set on every resume upload: candidate id (from name) + resume-version hash
function setCandidateContext(){
  try {
    const name = (detectResumeName(resumeText) || "candidate").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "candidate";
    localStorage.setItem("autohire_active_candidate_id", name);
    localStorage.setItem("autohire_active_resume_hash", resumeHash(resumeText));
  } catch(e){ console.warn("could not set candidate context", e); }
}

// Candidate-specific evaluation lookup, keyed by candidate + resume-version + job.
// If the resume changes the hash changes -> no stale evaluation is returned.
function getCandidateJobEvaluation(j){
  try {
    const candidateId = localStorage.getItem("autohire_active_candidate_id");
    const resumeHashV = localStorage.getItem("autohire_active_resume_hash");
    if (!candidateId || !j || !j.url) return null;
    const all = JSON.parse(localStorage.getItem("autohire_candidate_job_evaluations_v1") || "{}");
    return all[candidateId + "::" + (resumeHashV || "") + "::" + j.url] || null;
  } catch (e) { console.warn("Could not read candidate-specific evaluation", e); return null; }
}

// Mandatory-requirement gates for jobs that declare them (the Entrata Head of Service
// Operations India role). A failed mandatory gate cannot be hidden by a high score.
// These are EVIDENCE checks against the uploaded resume — not a fit score.
const MANDATORY_GATES = {
  "https://in.linkedin.com/jobs/view/head-of-service-operations-india-at-entrata-india-4490307609": [
    { c: "15+ years progressive operations / shared services / BPO",
      p: [/\b(?:15|16|17|18|19|20|21|22|23|24|25)\s*\+?\s*years\b/i], alt: /\b(?:shared\s+services|bpo|contact\s+center)\b[^\n]{0,80}\byears\b/i },
    { c: "24x7 operations across voice, data and document processing",
      p: [/24\s*[x\u00d7]\s*7|24\/7|round[\s-]*the[\s-]*clock|24\s*hours/i, /\bvoice\b/i, /\b(?:data\s+entry|document\s+processing|invoice|data\s+export)\b/i], min: 2 },
    { c: "Production AI / RPA / automation with measurable efficiency gains",
      p: [/\b(?:rpa|automation|conversational\s+ai|genai|gen\s+ai|artificial\s+intelligence)\b/i], alt: /\b(?:uipath|kore\.ai|agentforce|document\s+ai)\b/i },
    { c: "SaaS / modern operational technology stack",
      p: [/\bsaas\b|software[\s-]*as[\s-]*a[\s-]*service|\bcloud\b/i] },
    { c: "Shared-services transition to lower-cost locations",
      p: [/shared[\s-]*services.*(?:transition|migration|expansion)|offshore|lower[\s-]*cost|nearshore/i] },
    { c: "Pune operating environment / willingness to relocate",
      p: [/\bpune\b/i] },
    { c: "AI platforms — UiPath / Kore.ai / Agentforce / Document AI",
      p: [/\b(?:uipath|kore\.ai|agentforce|document\s+ai)\b/i] },
    { c: "Lean / Six Sigma",
      p: [/\b(?:lean\s+six\s+sigma|six\s+sigma|green\s+belt|black\s+belt|yellow\s+belt)\b/i] }
  ]
};

// Check the resume against a job's mandatory gates. Returns { gates, met, total } or null.
// No score is produced — only evidence status (met / partial / not_evidenced).
function checkMandatoryGates(j){
  if (!j || !j.url || !MANDATORY_GATES[j.url] || !resumeText) return null;
  const blob = (resumeText + " " + resumeExtras).toLowerCase();
  const gates = MANDATORY_GATES[j.url].map(g => {
    let hits = 0, evidence = "";
    for (const re of g.p) { const m = blob.match(re); if (m) { hits++; if (!evidence) evidence = m[0]; } }
    if (!hits && g.alt) { const m = blob.match(g.alt); if (m) { hits = 1; evidence = m[0]; } }
    const need = g.min || 1;
    const status = hits >= need ? "met" : (hits > 0 ? "partial" : "not_evidenced");
    return { criterion: g.c, status, evidence };
  });
  const met = gates.filter(g => g.status === "met").length;
  return { gates, met, total: gates.length };
}

// Replaces the keyword-ratio yourFit. Returns null (badge hidden) unless a validated
// candidate-specific evaluation is attached.
function yourFit(j){
  const ev = getCandidateJobEvaluation(j);
  if (!ev || ev.status !== "complete" || ev.validated !== true) return null;
  if (!Number.isFinite(ev.matchScore)) return null;
  return Math.max(0, Math.min(100, Math.round(ev.matchScore)));
}

function userFitExplain(j){
  const ev = getCandidateJobEvaluation(j);
  const gates = checkMandatoryGates(j);
  if (!ev || ev.status !== "complete" || ev.validated !== true) {
    let msg = "This uploaded resume has not been independently evaluated against the complete job description. The displayed AI score belongs to the built-in reference profile and must not be treated as your score.";
    if (gates) {
      const failed = gates.gates.filter(g => g.status !== "met").length;
      msg += " Mandatory-requirement check: " + gates.met + " of " + gates.total + " evidenced" + (failed ? " (" + failed + " not yet evidenced)" : "") + ".";
    }
    return msg;
  }
  const strengths = Array.isArray(ev.strengths) ? ev.strengths : [];
  const gaps = Array.isArray(ev.gaps) ? ev.gaps : [];
  return "Candidate-specific evaluation: " + ev.matchScore + "/100. Supported requirements: " + strengths.length + "; gaps or unverified requirements: " + gaps.length + ".";
}

function genieSayFit(j){
  const ev = getCandidateJobEvaluation(j);
  const gates = checkMandatoryGates(j);
  if (!ev || ev.status !== "complete" || ev.validated !== true) {
    let h = "I cannot give this uploaded resume a genuine fit percentage yet. The <b>" + j.matchScore + "/100</b> score is the precomputed reference-profile score, not an evaluation of the currently uploaded resume. A candidate-specific evaluation must compare the complete resume with the complete job description and verify evidence for mandatory criteria.";
    if (gates) {
      h += "<br><b>Mandatory-requirement check (resume evidence — not a score):</b><br>";
      h += gates.gates.map(g => "\u2022 " + g.criterion + " \u2014 <b>" + g.status.replace(/_/g, " ") + "</b>" + (g.evidence ? " (\"" + esc(g.evidence) + "\")" : "")).join("<br>");
    }
    genieSay(h);
    return;
  }
  const strengths = Array.isArray(ev.strengths) ? ev.strengths : [];
  const gaps = Array.isArray(ev.gaps) ? ev.gaps : [];
  genieSay("Candidate-specific fit for <b>" + esc(j.company) + "</b>: <b>" + ev.matchScore + "/100</b>. <b>Evidence-backed strengths:</b> " + (strengths.length ? strengths.map(x => esc(x.requirement || x)).join("; ") : "None recorded") + ". <b>Gaps:</b> " + (gaps.length ? gaps.map(x => esc(x.requirement || x)).join("; ") : "None recorded") + ".");
}
// === END SCORING SAFETY PATCH (v16) ===
'''
assert '"""' not in SAFETY, "safety block contains triple double-quotes"
ART.write_text(SAFETY, encoding="utf-8")
print(f"saved scoring-safety artifact -> {ART} ({len(SAFETY)} bytes)")

SENT_START = "// === SCORING SAFETY PATCH (v16) ==="
SENT_END = "// === END SCORING SAFETY PATCH (v16) ==="
py = BUILDER.read_text(encoding="utf-8")
marker = "init();\n</script>"
assert py.count(marker) == 1, f"init marker count = {py.count(marker)}"
if SENT_START in py:
    py = re.sub(re.escape(SENT_START) + r".*?" + re.escape(SENT_END) + r"\n*", "", py, flags=re.S)
    print("removed previous scoring-safety injection (re-running)")
py = py.replace(marker, SAFETY + "\n\ninit();\n</script>", 1)
BUILDER.write_text(py, encoding="utf-8")
print(f"injected scoring-safety patch into {BUILDER}")
print("done.")
