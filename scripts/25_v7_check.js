// v7 verification — resume-aware re-rank, CV-Help "Using" banner, company research
// panel + company-specific questions-to-ask, refresh toast.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR:' + e.message));
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto('file://' + path.resolve('/home/z/my-project/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await page.waitForTimeout(200);
  const log = [];
  const ok = (n, v) => log.push(`${v ? '✓' : '✗'} ${n}`);

  // 1. active-resume badge: built-in Srikant initially
  ok('Active-resume badge shows Srikant (built-in) on load', await page.$eval('#active-resume-badge', e => /Srikant/i.test(e.textContent) && /built-in/i.test(e.textContent)));

  // 2. upload a fake resume (Ishu) -> analyze -> badge updates + sort switches + top-fit banner
  await page.click('.tab[data-tab="resume"]');
  await page.fill('#resume-text', "Ishu Rustagi\nSummary: 12+ years in customer experience operations.\nSkills: BPO, SLA, workforce planning, CSAT, dialer, quality, P&L, Six Sigma, GenAI, WNS, TaskUs.");
  await page.click('button[onclick="analyzeResume()"]');
  await page.waitForTimeout(250);
  const badge = await page.$eval('#active-resume-badge', e => e.textContent);
  ok('Badge updates to uploaded name (Ishu)', /Ishu/i.test(badge) && /uploaded/i.test(badge));
  ok('"Top fit" banner appears after re-rank', await page.$eval('#resume-out', e => /top fit/i.test(e.textContent)));
  // sort auto-switched to "yourfit"
  const sortVal = await page.$eval('#sort', e => e.value);
  ok('Jobs sort auto-switched to "yourfit"', sortVal === 'yourfit');
  // jobs tab re-ranked: top card has a "Your fit %" badge
  await page.click('.tab[data-tab="jobs"]');
  await page.waitForTimeout(150);
  const fitBadges = await page.$$eval('#job-list .fit, #job-list [class*=fit]', els => els.length).catch(() => 0);
  const jobCardTxt = await page.$eval('#job-list', e => e.textContent.slice(0, 200));
  ok('Jobs list shows a Your-fit % indicator', fitBadges > 0 || /fit\s*%/i.test(jobCardTxt));

  // 3. CV Help: "Using:" banner
  await page.click('.tab[data-tab="cv"]');
  await page.waitForTimeout(120);
  const cvVal = await page.$eval('#cv-job-select option:nth-child(2)', o => o.value).catch(() => '');
  if (cvVal) {
    try { await page.selectOption('#cv-job-select', cvVal); } catch (e) {}
    await page.waitForTimeout(180);
    const cvTxt = await page.$eval('#cv-out', e => e.textContent);
    ok('CV Help shows "Using: Ishu\'s resume" banner', /Using:/i.test(cvTxt) && /Ishu/i.test(cvTxt));
    ok('CV Help generates tailored resume from the uploaded resume (not Srikant\'s sample)', /generated from your uploaded resume/i.test(cvTxt) && !/built for Srikant/.test(cvTxt));
  } else {
    ok('CV Help has a selectable job', false);
  }

  // 4. Interview Prep: company research panel + company-specific questions-to-ask
  await page.click('.tab[data-tab="prep"]');
  await page.waitForTimeout(120);
  // pick AM InfoWeb (has a brief)
  const amVal = await page.$$eval('#prep-job-select option', os => {
    const o = os.find(o => /AM InfoWeb/i.test(o.textContent));
    return o ? o.value : '';
  });
  if (amVal) {
    try { await page.selectOption('#prep-job-select', amVal); } catch (e) {}
    await page.waitForTimeout(280);
    // v11: prep is now sub-tabbed. Company Overview is default.
    const clickSub = async (label) => { await page.click(`.subtab >> text=${label}`); await page.waitForTimeout(150); };
    const hasBrief = await page.$('.brief');
    ok('Prep shows company research (.brief) on Company Overview', !!hasBrief);
    // walk the sub-tabs and confirm each field lives in its own panel
    await clickSub('Selection Process');
    const procTxt = await page.$eval('.subpane', e => e.textContent).catch(() => '');
    const hasRecruitment = /recruitment/i.test(procTxt);
    await clickSub('Salary & increments');
    const salTxt = await page.$eval('.subpane', e => e.textContent).catch(() => '');
    const hasSalary = /salary/i.test(salTxt) && /increment/i.test(salTxt);
    await clickSub('Employee Reviews');
    const revTxt = await page.$eval('.subpane', e => e.textContent).catch(() => '');
    const hasCulture = /culture/i.test(revTxt);
    ok('Brief fields spread across sub-tabs (recruitment + salary + culture)', hasRecruitment && hasSalary && hasCulture);
    // Q&A lives in the Interview Prep sub-tab
    await clickSub('Interview Prep');
    const askCount = await page.$$eval('.q-cat li', els => els.length);
    ok('Questions-to-ask list expanded (company-specific + universal)', askCount >= 8);
    const accCount = await page.$$eval('.q-acc', els => els.length);
    ok('Prep renders >=19 accordion Q items', accCount >= 19);
    // find + expand a company-specific question
    const toggles = await page.$$('.q-toggle');
    let expanded = false;
    for (const t of toggles) {
      const txt = await t.textContent();
      if (/read on.*business|leadership style fit/i.test(txt)) {
        await t.click();
        await page.waitForTimeout(150);
        const ans = await page.$eval('.q-acc.open .q-answer', e => e.textContent).catch(() => '');
        if (ans.length > 120) expanded = true;
        break;
      }
    }
    ok('Company-specific question expands to a real answer (>120 chars)', expanded);
  } else {
    ok('AM InfoWeb option present in prep select', false);
  }

  // 5. refresh toast: set the sessionStorage flag the button sets, reload, expect toast
  await page.evaluate(() => sessionStorage.setItem('justRefreshed', '1'));
  await page.reload({ waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  const toastShown = await page.$eval('#toast', e => e.classList.contains('show')).catch(() => false);
  ok('Refresh toast shown after reload', toastShown);

  // console/page errors
  const serious = errors.filter(e => !e.includes('favicon') && !e.includes('pdf.worker') && !e.includes('net::ERR') && !e.includes('SpeechRecognition'));
  ok(`No serious page errors (${serious.length})`, serious.length === 0);

  console.log(log.join('\n'));
  const p = log.filter(l => l.startsWith('✓')).length;
  console.log(`\n${p}/${log.length} v7 checks passed`);
  if (serious.length) console.log('Errors:\n' + serious.slice(0, 4).join('\n'));
  await browser.close();
  process.exit(p === log.length ? 0 : 1);
})();
