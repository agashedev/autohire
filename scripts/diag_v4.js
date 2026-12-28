// Diagnostic: upload the resume PDF, then inspect what parseResumeV2 produces from
// the extracted text, what activeIsOwn() returns, and what renderCVHelp renders for
// TaskUs. Reveals why the stop-notice fires (or appears to fire) for a PDF upload.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage();
  p.on('dialog', d => d.dismiss().catch(() => {}));
  await p.goto('file://' + path.resolve('/home/z/my-project/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await p.waitForTimeout(1200);
  await p.setInputFiles('#resume-file', '/tmp/render/resume_srikant.pdf');
  let txt = '';
  for (let i = 0; i < 40; i++) {
    txt = await p.$eval('#resume-text', e => e.value).catch(() => '');
    if (txt && txt.length > 200) break;
    await p.waitForTimeout(500);
  }
  console.log('=== extracted text (first 1200 chars) ===');
  console.log(txt.slice(0, 1200));
  console.log('\n=== extracted text (chars 1200-2400) ===');
  console.log(txt.slice(1200, 2400));

  const diag = await p.evaluate(() => {
    const rt = resumeText || '';
    const prof = parseResumeV2(rt);
    return {
      resumeTextLen: rt.length,
      own: activeIsOwn(),
      name: prof.name,
      errors: prof.errors,
      warnings: prof.warnings,
      expCount: prof.experience.length,
      roles: prof.experience.map(e => ({ c: e.company, t: e.title, d: e.dates, b: e.bullets.length })),
      skillsCount: prof.skills.length,
      eduCount: prof.education.length,
    };
  });
  console.log('\n=== parseResumeV2 diagnostics ===');
  console.log(JSON.stringify(diag, null, 2));

  // try clientTailorResumeV2 for TaskUs directly
  await p.click('.tab[data-tab="cv"]');
  await p.waitForTimeout(150);
  const opts = await p.$$eval('#cv-job-select option', os => os.map(o => ({ v: o.value, t: o.textContent })));
  const tu = opts.find(o => /TaskUs/i.test(o.t));
  await p.selectOption('#cv-job-select', tu.v);
  await p.waitForTimeout(400);
  const render = await p.evaluate(() => {
    const out = document.getElementById('cv-out');
    const prev = document.querySelector('.resume-preview');
    // find ANY element whose own text contains "Resume generation stopped"
    const stopEls = [...document.querySelectorAll('*')].filter(e =>
      e.textContent.includes('Resume generation stopped') && [...e.children].every(c => !c.textContent.includes('Resume generation stopped')));
    return {
      outHead: out ? out.textContent.replace(/\s+/g, ' ').slice(0, 300) : '(no cv-out)',
      previewExists: !!prev,
      hasStopNotice: document.body.textContent.includes('Resume generation stopped'),
      stopElCount: stopEls.length,
      stopEl0: stopEls[0] ? stopEls[0].outerHTML.slice(0, 300) : '(none)',
      coverText: (document.getElementById('cover') || {}).textContent || '',
      bulletsText: (document.getElementById('bullets') || {}).textContent || '',
    };
  });
  // also probe whether clientCoverLetterV2 throws for TaskUs
  const coverProbe = await p.evaluate((optv) => {
    const j = JOBS.find(x => x.url === optv);
    let err = '';
    let len = 0;
    try { const r = clientCoverLetterV2(j); len = r.length; } catch (e) { err = String(e.message || e).slice(0, 200); }
    let rerr = ''; let rlen = 0;
    try { const r = clientTailorResumeV2(j); rlen = r.length; } catch (e) { rerr = String(e.message || e).slice(0, 200); }
    return { coverErr: err, coverLen: len, resumeErr: rerr, resumeLen: rlen };
  }, tu.v);
  console.log('\n=== renderCVHelp (TaskUs) ===');
  console.log(JSON.stringify(render, null, 2));
  console.log('\n=== V2 builder probe (TaskUs) ===');
  console.log(JSON.stringify(coverProbe, null, 2));

  await b.close();
})();
