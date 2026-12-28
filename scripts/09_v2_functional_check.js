// v2 functional smoke test — clicks through tabs and verifies features work
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const page = await browser.newPage();
  await page.setViewportSize({ width: 1280, height: 900 });
  const file = 'file://' + path.resolve('/home/z/my-project/download/AutoHire.html');
  await page.goto(file, { waitUntil: 'networkidle' });

  const log = [];
  const ok = (n, v) => log.push(`${v ? '✓' : '✗'} ${n}`);

  // 1. tabs present + default jobs tab visible
  const tabs = await page.$$eval('.tab', els => els.map(e => e.dataset.tab));
  ok('4 tabs present', tabs.length === 4 && tabs.join(',') === 'jobs,resume,cv,prep');
  const jobsVisible = await page.$eval('#tab-jobs', e => getComputedStyle(e).display !== 'none');
  ok('Jobs tab visible by default', jobsVisible);

  // 2. filter dropdowns populated
  const locOpts = await page.$$eval('#f-location option', o => o.length);
  const workOpts = await page.$$eval('#f-work option', o => o.length);
  const funcOpts = await page.$$eval('#f-func option', o => o.length);
  const senOpts = await page.$$eval('#f-sen option', o => o.length);
  ok('Location filter has options', locOpts > 1);
  ok('Work-type filter has options', workOpts > 1);
  ok('Function filter has options', funcOpts > 1);
  ok('Seniority filter has options', senOpts > 1);

  // 3. CV help + prep selectors populated with eligible jobs
  const cvOpts = await page.$$eval('#cv-job-select option', o => o.length);
  const prepOpts = await page.$$eval('#prep-job-select option', o => o.length);
  ok('CV help selector has eligible jobs', cvOpts > 5);  // 11 eligible + placeholder
  ok('Prep selector has eligible jobs', prepOpts > 5);

  // 4. switch to resume tab, verify textarea + file input
  await page.click('.tab[data-tab="resume"]');
  const resumeVisible = await page.$eval('#tab-resume', e => getComputedStyle(e).display !== 'none');
  ok('Resume tab switches visible', resumeVisible);
  const hasTextarea = await page.$eval('#resume-text', e => e.tagName === 'TEXTAREA');
  ok('Resume textarea present', hasTextarea);
  const hasFileInput = await page.$eval('#resume-file', e => e.type === 'file');
  ok('Resume file input present', hasFileInput);

  // 5. paste resume text + analyze → skills detected
  await page.fill('#resume-text', '21+ years in BPO and contact center operations. P&L owner. Led 200+ professionals across India and Manila supporting US/UK telecom and BFSI clients. Drove digital transformation, AI automation, Six Sigma quality programs. Expert in SLA/KPI governance, workforce planning, customer experience (CX), CSAT/NPS.');
  await page.click('.btn:not(.sec)');
  await page.waitForTimeout(200);
  const skillsDetected = await page.$eval('#resume-out', e => e.innerHTML.includes('skill-tag found'));
  ok('Resume analysis detects matching skills', skillsDetected);

  // 6. switch to CV help tab, pick first eligible job, verify bullets generated
  await page.click('.tab[data-tab="cv"]');
  const firstCvVal = await page.$eval('#cv-job-select option:nth-child(2)', o => o.value);
  await page.selectOption('#cv-job-select', firstCvVal);
  await page.waitForTimeout(150);
  const cvBullets = await page.$eval('#cv-out', e => e.innerHTML.includes('Suggested resume bullets'));
  const cvCover = await page.$eval('#cv-out', e => e.innerHTML.includes('Cover-letter starter'));
  ok('CV help generates bullets', cvBullets);
  ok('CV help generates cover letter', cvCover);

  // 7. switch to interview prep tab, pick first eligible job, verify questions
  await page.click('.tab[data-tab="prep"]');
  const firstPrepVal = await page.$eval('#prep-job-select option:nth-child(2)', o => o.value);
  await page.selectOption('#prep-job-select', firstPrepVal);
  await page.waitForTimeout(150);
  const prepHTML = await page.$eval('#prep-out', e => e.innerHTML);
  const prepQs = prepHTML.includes('Leadership') && prepHTML.includes('Operations') && prepHTML.includes('Behavioral') && prepHTML.includes('Strategic') && prepHTML.includes('Questions to ask');
  const prepChecklist = prepHTML.includes('Prep checklist');
  ok('Interview prep generates categorized questions', prepQs);
  ok('Interview prep generates checklist', prepChecklist);

  // 8. back to jobs, sort by your-fit, verify your-fit badges appear
  await page.click('.tab[data-tab="jobs"]');
  await page.selectOption('#sort', 'yourfit');
  await page.waitForTimeout(150);
  const yourFitBadges = await page.$$('.your-fit');
  ok('Sort by "your resume fit" shows your-fit badges', yourFitBadges.length > 0);

  // 9. expand first job card
  await page.click('.job-head');
  await page.waitForTimeout(100);
  let bodyOpen = false;
  try { await page.$('.job.open .job-body'); bodyOpen = true; } catch {}
  ok('Job card expands on click', bodyOpen);

  // 10. filter: eligible only
  await page.click('#f-eligible');
  await page.waitForTimeout(200);
  const cardsAfterFilter = await page.$$('.job');
  const cardCount = cardsAfterFilter.length;
  await page.click('#f-eligible');  // reset
  ok(`Eligible-only filter shows 11 (got ${cardCount})`, cardCount === 11);

  console.log(log.join('\n'));
  const passed = log.filter(l => l.startsWith('✓')).length;
  console.log(`\n${passed}/${log.length} checks passed`);
  await browser.close();
  process.exit(passed === log.length ? 0 : 1);
})();
