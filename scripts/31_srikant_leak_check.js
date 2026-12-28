// v9 — Srikant-leak regression check. With an UPLOADED (non-Srikant) resume active,
// no tailored CV / cover letter / suggested bullets / Genie why- or summarize-answer
// may contain Srikant-framed phrases ("21+ years across BPO, BFSI", "200+ BPO
// professionals", "Inspiretek", "Galaxy BPM", "Max New York Life", "Srikant Kollu").
// These phrases come from j.strengths/j.summary (analysis of the built-in profile);
// any client-side content that still pulls from them leaks Srikant into the user's output.
const { chromium } = require('playwright');
const path = require('path');

const SRIKANT = /21\+ years across BPO, BFSI|200\+ BPO professionals|Inspiretek|Galaxy BPM|Max New York Life|Srikant Kollu/i;
const SAKSHI = [
  'Sakshi Sharma',
  'Senior Operations Manager',
  'New Delhi | sakshi@email.com',
  '',
  'Summary',
  '12+ years in BPO and customer experience operations.',
  '',
  'Experience',
  'Senior Ops Manager — Concentrix, 2020-present',
  '- Led a team of 150 associates across 3 service lines, improving CSAT from 82% to 91%.',
  '- Drove SLA compliance to 98% by re-engineering the escalation workflow.',
  'Team Manager — Wipro, 2017-2020',
  '- Managed 45 agents and reduced attrition by 22%.'
].join('\n');

(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve('/home/z/my-project/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await p.waitForTimeout(400);
  // upload Sakshi
  await p.click('.tab[data-tab="resume"]');
  await p.fill('#resume-text', SAKSHI);
  await p.click('button[onclick="analyzeResume()"]');
  await p.waitForTimeout(400);

  let pass = 0, fail = 0;
  const ok = (label, cond) => { if (cond) { pass++; } else { fail++; console.log('  ✗ ' + label); } };

  // check the top 6 jobs' tailored CV + cover + bullets
  await p.click('.tab[data-tab="cv"]');
  await p.waitForTimeout(100);
  const opts = (await p.$$eval('#cv-job-select option', os => os.map(o => o.value).filter(Boolean))).slice(0, 6);
  for (const url of opts) {
    await p.selectOption('#cv-job-select', url);
    await p.waitForTimeout(200);
    const rp = await p.$eval('.resume-preview', e => e.textContent).catch(() => '');
    const cover = await p.$eval('#cover', e => e.textContent).catch(() => '');
    const bullets = await p.$eval('#bullets', e => e.textContent).catch(() => '');
    ok(`CV #${url}: tailored resume has no Srikant phrase`, !SRIKANT.test(rp));
    ok(`CV #${url}: cover letter has no Srikant phrase`, !SRIKANT.test(cover));
    ok(`CV #${url}: bullets have no Srikant phrase`, !SRIKANT.test(bullets));
    ok(`CV #${url}: tailored resume is Sakshi's`, /Sakshi/.test(rp));
    ok(`CV #${url}: cover signed Sakshi`, /Sincerely,\s*Sakshi/i.test(cover));
  }

  // Genie why + summarize for the top 3 companies
  await p.click('.tab[data-tab="jobs"]');
  await p.waitForTimeout(100);
  await p.click('#genie-orb');
  await p.waitForTimeout(150);
  const ask = async (q) => {
    await p.fill('#gc-input', q);
    await p.press('#gc-input', 'Enter');
    await p.waitForTimeout(350);
    const bs = await p.$$eval('#gc-msgs .gc-bubble.genie', e => e.map(x => x.textContent.replace(/\s+/g, ' ')));
    return bs[bs.length - 1] || '';
  };
  const companies = ['TaskUs', 'WNS', 'Dutch'];
  for (const co of companies) {
    const why = await ask(`why ${co}?`);
    const sum = await ask(`summarize ${co}`);
    ok(`Genie "why ${co}" no Srikant phrase`, !SRIKANT.test(why));
    ok(`Genie "summarize ${co}" no Srikant phrase`, !SRIKANT.test(sum));
    ok(`Genie "why ${co}" flags not-evaluated / reference profile`, /not been independently evaluated|reference profile|not your score|built-in sample profile/i.test(why));
  }

  console.log(`\n${pass}/${pass + fail} Srikant-leak checks passed` + (errs.length ? ' | pageerrors: ' + errs.slice(0, 3) : ''));
  await b.close();
  process.exit(fail ? 1 : 0);
})();
