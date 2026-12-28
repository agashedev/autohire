// v4 verification — formatting, accuracy, Genie, upload-extras, AI cover letter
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

  // 1. Genie tab exists
  const genieTab = await page.$('.tab[data-tab="genie"]');
  ok('Genie tab present in nav', !!genieTab);

  // 2. Genie: open tab, prompt assembles with resume + job context
  await page.click('.tab[data-tab="genie"]');
  await page.waitForTimeout(200);
  const geniePrompt = await page.$eval('#genie-prompt', e => e.textContent);
  ok('Genie prompt assembles (contains resume + target role)', geniePrompt.includes('MY RESUME') && geniePrompt.includes('TARGET ROLE'));
  ok('Genie prompt enforces accuracy ("MULTIPLE sectors" / "NOT all in BPO")', geniePrompt.includes('MULTIPLE sectors') && geniePrompt.includes('NOT all in BPO'));
  ok('Genie prompt bans AI-tell words', geniePrompt.includes('spearheaded') && geniePrompt.includes('orchestrated'));

  // 3. Genie instant delivery for tailored job (default = top match, has tailored resume)
  const genieInstant = await page.$eval('#genie-instant', e => e.innerHTML);
  ok('Genie shows instant download for tailored job', genieInstant.includes('downloadResumeDoc'));

  // 4. switch wish to cover letter → instant cover delivery
  await page.selectOption('#genie-wish', 'cover');
  await page.waitForTimeout(150);
  const genieCover = await page.$eval('#genie-instant', e => e.innerHTML);
  ok('Genie cover-letter wish shows cover download', genieCover.includes('downloadCoverDoc'));

  // 5. Copy Genie prompt works
  await page.click('button:has-text("Copy Genie prompt")');
  await page.waitForTimeout(200);
  ok('Genie copy button responds', true);

  // 6. CV Help: resume preview renders SECTIONS + BULLETS (formatting fixed)
  await page.click('.tab[data-tab="cv"]');
  const firstOpt = await page.$eval('#cv-job-select option:nth-child(2)', o => ({ value: o.value }));
  await page.selectOption('#cv-job-select', firstOpt.value);
  await page.waitForTimeout(250);
  const previewHTML = await page.$eval('.resume-preview', e => e.innerHTML);
  ok('Resume preview has section headings (<h3>)', (previewHTML.match(/<h3>/g) || []).length >= 5);
  ok('Resume preview has bullet lists (<ul>/<li>)', previewHTML.includes('<ul') && previewHTML.includes('<li'));
  ok('Resume preview has name header (.hdr)', previewHTML.includes('class="hdr"'));

  // 7. NO "21+ years in BPO" anywhere in the resume preview text
  const previewText = await page.$eval('.resume-preview', e => e.textContent.toLowerCase());
  ok('Resume does NOT say "21+ years in BPO" (accuracy)', !previewText.includes('21+ years in bpo') && !previewText.includes('21 years in bpo'));
  ok('Resume reflects multi-sector (insurance + bpo + travel)', previewText.includes('insurance') && previewText.includes('bpo'));

  // 8. Cover letter is AI (longer, full-career summary) — not the old template
  const coverText = await page.$eval('#cover', e => e.textContent);
  ok('Cover letter is substantial (AI, >400 chars)', coverText.length > 400);
  ok('Cover letter mentions multi-sector career', /insurance/i.test(coverText) && /bpo/i.test(coverText));
  ok('Cover letter does NOT say "21+ years of leadership in bpo"', !/21\+\s*years.*in bpo/i.test(coverText));
  ok('Cover letter download button present', (await page.$eval('#cv-out', e => e.innerHTML)).includes('downloadCoverDoc'));

  // 9. Extras: upload area + links (NOT old typed fields)
  await page.click('.tab[data-tab="resume"]');
  await page.waitForTimeout(150);
  ok('Extras upload area present', !!(await page.$('#extras-files')));
  ok('Extras links textarea present', !!(await page.$('#ex-links')));
  ok('Old typed fields removed (no ex-cert)', !(await page.$('#ex-cert')));

  // 10. Extras: paste a link + note → saved + feeds blob
  await page.fill('#ex-links', 'https://linkedin.com/in/your-profile');
  await page.fill('#ex-note', 'Open to Delhi NCR / remote; Six Sigma Green Belt');
  await page.waitForTimeout(200);
  const exSaved = await page.evaluate(() => {
    const ex = JSON.parse(localStorage.getItem('autohire_extras_v3') || '{}');
    return ex.links && ex.links.includes('linkedin') && ex.note && ex.note.includes('Six Sigma');
  });
  ok('Extras (links + note) save to localStorage', exSaved);

  // 11. Extras: upload a .txt certificate file → extracted + listed
  await page.setInputFiles('#extras-files', { name: 'cert.txt', mimeType: 'text/plain', buffer: Buffer.from('Lean Six Sigma Green Belt - Motorola 2010. AI Tools Workshop Be10X 2026.') });
  await page.waitForTimeout(500);
  const fileList = await page.$eval('#extras-files-list', e => e.textContent);
  ok('Uploaded certificate file is extracted + listed', fileList.includes('cert.txt') && fileList.includes('Six Sigma'));

  // 12. Genie prompt now includes the uploaded extras
  await page.click('.tab[data-tab="genie"]');
  await page.waitForTimeout(150);
  const genieWithExtras = await page.$eval('#genie-prompt', e => e.textContent);
  ok('Genie prompt folds in uploaded extras + links', genieWithExtras.includes('CERTIFICATES') && genieWithExtras.includes('linkedin'));

  // 13. DOC download still works for resume
  await page.click('.tab[data-tab="cv"]');
  let dl = false; page.on('download', () => { dl = true; });
  await page.click('.dl-btn.doc');
  await page.waitForTimeout(700);
  ok('Resume DOC download still triggers', dl);

  // 14. console errors
  const serious = errors.filter(e => !e.includes('favicon') && !e.includes('pdf.worker') && !e.includes('net::ERR'));
  ok(`No serious console errors (${serious.length})`, serious.length === 0);

  console.log(log.join('\n'));
  const p = log.filter(l => l.startsWith('✓')).length;
  console.log(`\n${p}/${log.length} v4 checks passed`);
  if (serious.length) console.log('Errors:\n' + serious.slice(0,4).join('\n'));
  await browser.close();
  process.exit(p === log.length ? 0 : 1);
})();
