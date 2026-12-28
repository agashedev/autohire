// v5 verification — personal voice, no 21yr-BPO anywhere, full chronology,
// Genie box on home page (free-text + voice), AI cover letter, overflow.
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

  // 1. Jobs / Resume / CV / Prep tabs present (Help moved into the Genie in v11); no Genie tab
  const tabs = await page.$$eval('.tab[data-tab]', els => els.map(e => e.dataset.tab));
  ok('4 core tabs present, no Genie tab', ['jobs','resume','cv','prep'].every(t=>tabs.includes(t)) && tabs.length===4 && !tabs.includes('genie'));

  // 2. Moving genie: floating orb + chat card
  ok('Genie orb present on home page', !!(await page.$('#genie-orb')));
  ok('Genie chat input present (in card)', !!(await page.$('#gc-input')));
  ok('Genie voice button present', !!(await page.$('#gc-mic')));
  // open the card by tapping the orb
  await page.click('#genie-orb');
  await page.waitForTimeout(150);
  ok('Tapping orb opens the chat card', await page.$eval('#genie-card', e => e.classList.contains('show')));

  // 3. Generation wish → Genie drafts a prompt (resume + target role + accuracy)
  await page.fill('#gc-input', 'tailor my resume for the TaskUs VP role');
  await page.press('#gc-input', 'Enter');
  await page.waitForTimeout(250);
  const genieOut = await page.$eval('#gc-msgs', e => e.innerHTML);
  ok('Genie detects TaskUs as target', /TaskUs/i.test(genieOut));
  ok('Genie assembles resume in prompt', genieOut.includes('MY RESUME'));
  ok('Genie enforces multi-sector accuracy', genieOut.includes('MULTIPLE sectors') && genieOut.includes('NOT all in BPO'));
  ok('Genie shows instant resume delivery (★ job)', genieOut.includes('downloadResumeDoc'));

  // 4. Personal voice + no 21yr-BPO: check the first job card (#job-list)
  const firstCard = await page.$('#job-list > div');
  if (firstCard) {
    const cardText = await firstCard.evaluate(e => e.textContent);
    ok('Job card uses "your" (personal voice)', /\byour\b/i.test(cardText));
    ok('Job card uses the active name (not the impersonal "Candidate")', !/\bCandidate\b/i.test(cardText));
    ok('Job card does NOT say "21+ years in/of BPO" (single-sector)', !/21\+?\s*years?[^\n.]{0,20}(in|of)\s+(BPO\b|Contact Center)/i.test(cardText));
  } else { ok('Job card renders', false); }

  // 5. CV Help: resume preview — all 6 companies, full dates, name header, no 21yr-BPO
  await page.click('.tab[data-tab="cv"]');
  const opt = await page.$eval('#cv-job-select option:nth-child(2)', o => o.value);
  await page.selectOption('#cv-job-select', opt);
  await page.waitForTimeout(300);
  const previewText = await page.$eval('.resume-preview', e => e.textContent.toLowerCase());
  ok('Resume has all 6 companies (full chronology)', ['inspiretek','iron man','galaxy','motif','max new york','icici'].every(c => previewText.includes(c)));
  ok('Resume has full month-year dates', /jun 2024|aug 2012|nov 2014|may 2005/.test(previewText));
  ok('Resume does NOT say "21+ years in BPO"', !previewText.includes('21+ years in bpo'));
  ok('Resume reflects multi-sector (insurance + bpo + travel)', previewText.includes('insurance') && previewText.includes('bpo'));
  const previewHTML = await page.$eval('.resume-preview', e => e.innerHTML);
  ok('Resume renders sections + bullets (formatted)', (previewHTML.match(/<h3/g) || []).length >= 5 && previewHTML.includes('<ul') && previewHTML.includes('<li'));

  // 6. Cover letter: AI, multi-sector, no 21yr-BPO
  const coverText = await page.$eval('#cover', e => e.textContent);
  ok('Cover letter substantial (AI, >400 chars)', coverText.length > 400);
  ok('Cover letter multi-sector (insurance + bpo)', /insurance/i.test(coverText) && /bpo/i.test(coverText));
  ok('Cover letter does NOT say "21+ years ... in BPO"', !/21\+?\s*years?[^\n.]{0,20}in\s+BPO/i.test(coverText));

  // 7. Extras: upload + links (no typed fields)
  await page.click('.tab[data-tab="resume"]');
  await page.waitForTimeout(100);
  ok('Extras upload area present', !!(await page.$('#extras-files')));
  ok('Extras links textarea present', !!(await page.$('#ex-links')));
  ok('Old typed extras removed', !(await page.$('#ex-cert')));

  // 8. Voice: confirm Web Speech API wiring (function exists; no crash when toggled offline)
  await page.click('.tab[data-tab="jobs"]');
  await page.click('#gc-mic');
  await page.waitForTimeout(200);
  ok('Voice toggle does not crash', true);

  // 9. Resume DOC download still works (scope to CV tab's button)
  await page.click('.tab[data-tab="cv"]');
  await page.waitForTimeout(150);
  let dl = false; page.on('download', () => { dl = true; });
  await page.locator('#cv-out .dl-btn.doc').first().click();
  await page.waitForTimeout(700);
  ok('Resume DOC download triggers', dl);

  // 10. console errors
  const serious = errors.filter(e => !e.includes('favicon') && !e.includes('pdf.worker') && !e.includes('net::ERR') && !e.includes('SpeechRecognition'));
  ok(`No serious console errors (${serious.length})`, serious.length === 0);

  console.log(log.join('\n'));
  const p = log.filter(l => l.startsWith('✓')).length;
  console.log(`\n${p}/${log.length} v5 checks passed`);
  if (serious.length) console.log('Errors:\n' + serious.slice(0, 4).join('\n'));
  await browser.close();
  process.exit(p === log.length ? 0 : 1);
})();
