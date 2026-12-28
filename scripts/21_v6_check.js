// v6 verification — refresh button, Genie bar at top (not in jobs middle),
// interview-prep accordion with human answers + real numbers, resume master-resume note.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const page = await browser.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto('file://' + path.resolve('/home/z/my-project/download/AutoHire.html'), { waitUntil: 'networkidle' });
  const log = [];
  const ok = (n, v) => log.push(`${v ? '✓' : '✗'} ${n}`);

  // 1. Refresh button in header
  ok('Refresh button present in header', !!(await page.$('button.refresh-btn')));
  const refreshTxt = await page.$eval('button.refresh-btn', e => e.textContent.trim());
  ok('Refresh button labelled 🔄 Refresh', /🔄\s*Refresh/i.test(refreshTxt));

  // 2. Genie bar at the very top (above tabs), NOT inside the Jobs tab
  ok('Genie orb floats outside #tab-jobs (page-level)', await page.evaluate(() => {
    const g = document.getElementById('genie-orb');
    const jobs = document.getElementById('tab-jobs');
    return g && jobs && !jobs.contains(g);
  }));
  ok('Genie orb + chat card + voice present', !!(await page.$('#genie-orb')) && !!(await page.$('#genie-card')) && !!(await page.$('#gc-mic')));
  // Jobs tab no longer contains the genie hero
  ok('Jobs tab has stats/filters but no genie hero', await page.evaluate(() => {
    const j = document.getElementById('tab-jobs');
    return j && !j.querySelector('.genie-hero') && !!j.querySelector('#stats');
  }));

  // 3. Resume tab: master-resume note
  await page.click('.tab[data-tab="resume"]');
  await page.waitForTimeout(100);
  const resumeTabTxt = await page.$eval('#tab-resume', e => e.textContent);
  ok('Resume tab has "complete master resume" note', /complete master resume/i.test(resumeTabTxt) && /every single detail/i.test(resumeTabTxt));

  // 4. Interview Prep: accordion reveals human answers with real numbers
  await page.click('.tab[data-tab="prep"]');
  await page.waitForTimeout(100);
  // select the first job in the prep dropdown (TaskUs)
  const prepOpts = await page.$$eval('#prep-job-select option', os => os.map(o => o.value).filter(Boolean));
  ok('Prep job select has options', prepOpts.length > 0);
  if (prepOpts.length) {
    await page.selectOption('#prep-job-select', prepOpts[0]);
    await page.waitForTimeout(250);
    // the Q&A now lives in the "Interview Prep" sub-tab — click it
    await page.click('.subtab >> text=Interview Prep');
    await page.waitForTimeout(150);
    // there should be accordion items (.q-acc) with a toggle
    const accCount = await page.$$eval('.q-acc', els => els.length);
    ok('Prep renders accordion question items', accCount >= 15);
    // answers collapsed by default
    const openBefore = await page.$$eval('.q-acc.open', els => els.length);
    ok('Answers collapsed by default', openBefore === 0);
    // click the first toggle to expand
    await page.click('.q-toggle');
    await page.waitForTimeout(150);
    const openAfter = await page.$$eval('.q-acc.open', els => els.length);
    ok('Clicking a question expands its answer', openAfter === 1);
    // the revealed answer text
    const ansTxt = await page.$eval('.q-acc.open .q-answer', e => e.textContent);
    ok('Answer is substantial (>150 chars)', ansTxt.length > 150);
    ok('Answer carries real numbers/%', /\d{2,}/.test(ansTxt));
    ok('Answer references a real employer/project', /Galaxy|Credit One|Inspiretek|Max New York|ICICI|MakeMyTrip|Six Sigma/i.test(ansTxt));
    // no AI-tell words in the answer
    ok('Answer has no AI-tell words', !/spearhead|orchestrat|leverag|synerg|passionate|results-driven|proven track record|seamless|holistic/i.test(ansTxt));
  }

  // 5. Genie works from the floating orb + chat card
  await page.click('.tab[data-tab="jobs"]');
  await page.click('#genie-orb');
  await page.waitForTimeout(150);
  await page.fill('#gc-input', 'prep me for a TaskUs interview');
  await page.press('#gc-input', 'Enter');
  await page.waitForTimeout(250);
  const genieOut = await page.$eval('#gc-msgs', e => e.innerHTML);
  ok('Genie assembles prompt from chat card', genieOut.includes('MY RESUME') && /TaskUs/i.test(genieOut));

  // 6. console errors
  const serious = errors.filter(e => !e.includes('favicon') && !e.includes('pdf.worker') && !e.includes('net::ERR') && !e.includes('SpeechRecognition'));
  ok(`No serious console errors (${serious.length})`, serious.length === 0);

  console.log(log.join('\n'));
  const p = log.filter(l => l.startsWith('✓')).length;
  console.log(`\n${p}/${log.length} v6 checks passed`);
  if (serious.length) console.log('Errors:\n' + serious.slice(0, 4).join('\n'));
  await browser.close();
  process.exit(p === log.length ? 0 : 1);
})();
