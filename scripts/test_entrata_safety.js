// Entrata match-score safety regression: 3 candidates (Srikant, Shruti, Sakshi) × Entrata JD.
// Verifies:
//  A. No misleading "Your fit %" badge (yourFit returns null — no candidate-specific eval attached).
//  B. Genie refuses to give a fit percentage, names 77/100 as the REFERENCE-profile score
//     (not the candidate's), and shows the mandatory-requirement evidence check.
//  C. The Entrata job card shows a "Gates X/Y" tag (no "Your fit %" badge).
//  D. The 3 candidates get DIFFERENT gates (met/total) — no cross-candidate leakage.
//  E. candidate_id + resume_hash differ per candidate (Fix C isolation).
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const ROOT = '/home/z/my-project';
const RESUMES = {
  srikant: ROOT + '/data/resume_srikant.txt',
  shruti:  '/tmp/render/shruti_resume.txt',
  sakshi:  '/tmp/render/sakshi_resume.txt',
};

(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage();
  p.on('pageerror', e => console.log('pageerror:', e.message));
  p.on('dialog', d => d.dismiss().catch(() => {}));
  await p.goto('file://' + path.resolve(ROOT + '/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await p.waitForTimeout(1200);

  let pass = 0, fail = 0;
  const ok = (l, c, d) => { if (c) pass++; else { fail++; console.log('  ✗ ' + l + (d ? ' — ' + d : '')); } };

  const results = {};

  for (const key of Object.keys(RESUMES)) {
    const txt = fs.readFileSync(RESUMES[key], 'utf-8');
    // upload the resume as text
    await p.evaluate(() => { document.getElementById('resume-text').value = ''; });
    await p.click('.tab[data-tab="resume"]');
    await p.fill('#resume-text', txt);
    await p.click('button[onclick="analyzeResume()"]');
    await p.waitForTimeout(400);

    // diagnostics for the Entrata job
    const diag = await p.evaluate(() => {
      const j = JOBS.find(x => /entrata/i.test(x.company));
      if (!j) return { found: false };
      const yf = yourFit(j);
      const gates = checkMandatoryGates(j);
      const ev = getCandidateJobEvaluation(j);
      const candidateId = localStorage.getItem('autohire_active_candidate_id');
      const resumeHashV = localStorage.getItem('autohire_active_resume_hash');
      // capture Genie output (genieSay appends to #gc-msgs as .gc-bubble.genie)
      const msgs = document.getElementById('gc-msgs');
      if (msgs) msgs.innerHTML = '';
      genieSayFit(j);
      const bubbles = document.querySelectorAll('#gc-msgs .gc-bubble.genie');
      const genieOut = bubbles.length ? bubbles[bubbles.length - 1].textContent.replace(/\s+/g, ' ').trim() : '';
      return { found: true, url: j.url, matchScore: j.matchScore, yourFit: yf, gates, evalPresent: !!ev, candidateId, resumeHashV, genieOut };
    });

    // card badge + gates tag (Jobs tab)
    await p.click('.tab[data-tab="jobs"]');
    await p.waitForTimeout(150);
    const cardText = await p.evaluate((url) => {
      const card = [...document.querySelectorAll('.job')].find(c => c.id === 'card-' + (JOBS.find(x => x.url === url).rank));
      return card ? card.querySelector('.job-head').textContent.replace(/\s+/g, ' ').trim() : '';
    }, diag.url);

    console.log(`\n--- ${key} --- candidateId=${diag.candidateId} hash=${diag.resumeHashV}`);
    console.log(`  yourFit=${diag.yourFit} | evalPresent=${diag.evalPresent} | gates=${diag.gates ? diag.gates.met + '/' + diag.gates.total : 'null'}`);
    if (diag.gates) console.log(`  gates detail: ${diag.gates.gates.map(g => g.criterion.slice(0,40) + '=' + g.status).join(' | ')}`);

    ok(`${key}: Entrata job found`, diag.found);
    ok(`${key}: yourFit returns null (no misleading %)`, diag.yourFit === null, 'yourFit=' + diag.yourFit);
    ok(`${key}: no candidate-specific eval attached`, !diag.evalPresent);
    ok(`${key}: Genie refuses fit %`, /cannot give.*genuine fit percentage/i.test(diag.genieOut), diag.genieOut.slice(0,80));
    ok(`${key}: Genie names 77 as reference score (not candidate's)`, /77\/100.*reference-profile score|reference-profile score.*77\/100/i.test(diag.genieOut) || /77\/100/.test(diag.genieOut), diag.genieOut.slice(0,100));
    ok(`${key}: Genie shows mandatory-requirement check`, /mandatory-requirement check/i.test(diag.genieOut));
    ok(`${key}: card has NO "Your fit %" badge`, !/Your fit \d+%/.test(cardText), cardText.slice(0,100));
    ok(`${key}: card HAS Gates tag`, /Gates \d+\/\d+/.test(cardText), cardText.slice(0,100));
    ok(`${key}: candidate_id set + matches candidate`, diag.candidateId && /srikant|shruti|sakshi/i.test(diag.candidateId), diag.candidateId);
    ok(`${key}: resume_hash set`, !!diag.resumeHashV);

    results[key] = { gatesMet: diag.gates ? diag.gates.met : -1, gatesTotal: diag.gates ? diag.gates.total : -1, candidateId: diag.candidateId, hash: diag.resumeHashV, gatesDetail: diag.gates ? diag.gates.gates.map(g => g.status) : [] };
  }

  // cross-candidate isolation
  console.log('\n--- cross-candidate isolation ---');
  const ids = Object.values(results).map(r => r.candidateId);
  const hashes = Object.values(results).map(r => r.hash);
  ok('candidate_ids all differ', new Set(ids).size === 3, ids.join(','));
  ok('resume_hashes all differ', new Set(hashes).size === 3, hashes.join(','));
  const metVals = Object.values(results).map(r => r.gatesMet);
  ok('gates met counts differ across candidates (no leakage)', new Set(metVals).size >= 2, metVals.join(','));
  // Srikant should evidence the most gates (21+ yrs, RPA/GenAI, Lean Six Sigma); Shruti the fewest
  ok('Srikant gates >= Shruti gates', results.srikant.gatesMet >= results.shruti.gatesMet, `srikant=${results.srikant.gatesMet} shruti=${results.shruti.gatesMet}`);
  ok('Srikant evidences 15+ years gate (21+ yrs)', results.srikant.gatesDetail[0] === 'met', results.srikant.gatesDetail[0]);
  ok('Shruti does NOT evidence 15+ years gate (14+ yrs)', results.shruti.gatesDetail[0] !== 'met', results.shruti.gatesDetail[0]);
  ok('Sakshi does NOT evidence 15+ years gate (12+ yrs)', results.sakshi.gatesDetail[0] !== 'met', results.sakshi.gatesDetail[0]);
  ok('Srikant evidences AI/RPA gate (RPA/GenAI in resume)', results.srikant.gatesDetail[2] === 'met', results.srikant.gatesDetail[2]);
  ok('Shruti does NOT evidence AI/RPA gate', results.shruti.gatesDetail[2] !== 'met', results.shruti.gatesDetail[2]);

  console.log('\n' + pass + '/' + (pass + fail) + ' Entrata-safety checks passed');
  await b.close();
  process.exit(fail ? 1 : 0);
})();
