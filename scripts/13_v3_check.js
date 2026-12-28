// v3 functional check — tailored resume download, Q&A bank, extras, .pdf/.docx upload UI, ★ markers
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const page = await browser.newPage();
  // collect console errors
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.setViewportSize({ width: 1280, height: 900 });
  const file = 'file://' + path.resolve('/home/z/my-project/download/AutoHire.html');
  await page.goto(file, { waitUntil: 'networkidle' });

  const log = [];
  const ok = (n, v) => log.push(`${v ? '✓' : '✗'} ${n}`);

  // 1. resume upload accepts .pdf + .docx (accept attr)
  const accept = await page.$eval('#resume-file', e => e.accept);
  ok('Resume upload accepts .pdf + .docx', accept.includes('pdf') && accept.includes('docx'));

  // 2. CDN libraries loaded (jsPDF, mammoth, pdf.js) — these may be slow on CDN; check after a moment
  await page.waitForTimeout(1500);
  const libs = await page.evaluate(() => ({
    jspdf: !!window.jspdf,
    mammoth: !!window.mammoth,
    pdfjs: !!window.pdfjsLib
  }));
  ok('jsPDF loaded (for PDF download)', libs.jspdf);
  ok('mammoth.js loaded (for .docx upload)', libs.mammoth);
  ok('pdf.js loaded (for .pdf upload)', libs.pdfjs);

  // 3. profile extras textareas present
  const extrasIds = ['ex-cert','ex-ach','ex-edu','ex-extra','ex-hobby','ex-lang'];
  const extrasPresent = await page.evaluate(ids => ids.every(id => !!document.getElementById(id)), extrasIds);
  ok('Profile extras: 6 capture fields present', extrasPresent);

  // 4. type in a couple extras → save persists (switch to Resume tab first so fields are visible)
  await page.click('.tab[data-tab="resume"]');
  await page.waitForTimeout(150);
  await page.fill('#ex-cert', 'Six Sigma Black Belt, PMP');
  await page.fill('#ex-ach', 'Best Site Leader 2023');
  await page.waitForTimeout(200);
  const extrasSaved = await page.evaluate(() => {
    const ex = JSON.parse(localStorage.getItem('autohire_extras_v3') || '{}');
    return ex['ex-cert'] === 'Six Sigma Black Belt, PMP' && ex['ex-ach'] === 'Best Site Leader 2023';
  });
  ok('Extras save to localStorage', extrasSaved);

  // 5. ★ markers appear on tailored job cards (top 4 eligible) — switch back to Jobs
  await page.click('.tab[data-tab="jobs"]');
  await page.waitForTimeout(150);
  const starCards = await page.$$('.job h3 .tag[style*="accent2"]');
  ok('★ tailored-resume badges on job cards', starCards.length >= 4);

  // 6. CV Help: select the first tailored job → resume preview + download buttons appear
  await page.click('.tab[data-tab="cv"]');
  // first option with ★ is the TaskUs job (rank 1)
  const firstOpt = await page.$eval('#cv-job-select option:nth-child(2)', o => ({ value: o.value, text: o.textContent }));
  ok('CV selector marks tailored job with ★', firstOpt.text.includes('★'));
  await page.selectOption('#cv-job-select', firstOpt.value);
  await page.waitForTimeout(250);
  const cvHTML = await page.$eval('#cv-out', e => e.innerHTML);
  ok('CV Help shows tailored resume preview', cvHTML.includes('resume-preview'));
  ok('CV Help shows DOC download button', cvHTML.includes('downloadResumeDoc'));
  ok('CV Help shows PDF download button', cvHTML.includes('downloadResumePdf'));
  ok('CV Help shows Copy text button', cvHTML.includes('copyResumeText'));

  // 7. trigger DOC download (Blob) — intercept the download event
  let docDownloaded = false;
  page.on('download', d => { docDownloaded = true; });
  await page.click('.dl-btn.doc');
  await page.waitForTimeout(800);
  ok('DOC download triggers a file download', docDownloaded);

  // 8. Q&A bank: seeded answers present (3 from TaskUs)
  await page.click('.tab[data-tab="prep"]');
  await page.waitForTimeout(200);
  const qaCount = await page.evaluate(() => {
    const bank = JSON.parse(localStorage.getItem('autohire_qa_bank_v3') || '[]');
    return bank.length;
  });
  ok(`Q&A bank seeded with 3 answers (got ${qaCount})`, qaCount >= 3);

  // 9. findAnswer: type a seeded question → match appears
  await page.fill('#qa-question', 'How do you approach leading and developing large teams');
  await page.click('button:has-text("Find answer")');
  await page.waitForTimeout(200);
  const qaMatch = await page.$eval('#qa-find-out', e => e.innerHTML.includes('qa-match'));
  ok('Find answer surfaces cached seeded answer', qaMatch);

  // 10. add a new answer → saved + listed
  await page.fill('#qa-question', 'Why do you want to join our company?');
  await page.click('button:has-text("Add new answer")');
  await page.waitForTimeout(150);
  await page.fill('#qa-answer', 'I want to join because of the scale of your BPO operations and the opportunity to drive transformation.');
  await page.click('button:has-text("Save to answer bank")');
  await page.waitForTimeout(200);
  const qaAfter = await page.evaluate(() => JSON.parse(localStorage.getItem('autohire_qa_bank_v3')||'[]').length);
  ok(`Save answer grows bank (now ${qaAfter})`, qaAfter === qaCount + 1);

  // 11. console errors (block serious ones only)
  const serious = errors.filter(e => !e.includes('favicon') && !e.includes('pdf.worker') && !e.includes('net::ERR'));
  ok(`No serious console errors (${serious.length})`, serious.length === 0);

  console.log(log.join('\n'));
  const passed = log.filter(l => l.startsWith('✓')).length;
  console.log(`\n${passed}/${log.length} checks passed`);
  if (serious.length) console.log('Console errors:\n' + serious.slice(0,5).join('\n'));
  await browser.close();
  process.exit(passed === log.length ? 0 : 1);
})();
