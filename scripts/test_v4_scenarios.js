// v14 scenario test. Uploads the resume as a PDF (exercises extractPdfTextPreservingLayout
// -> parseResumeV2 -> clientTailorResumeV2), then for each of 4 distinct JDs verifies:
//  - candidate name extracted (not "Your Name")
//  - Professional Experience parsed into roles (no "could not be parsed" / placeholder)
//  - Iron Man Lifestyle / IML excluded
//  - "Changes made" panel populated
//  - tailored resume is one integrated document (no raw-dump / appended-original)
// Then downloads the TaskUs PDF and checks page count, and verifies stop-on-failure
// for an unparseable resume.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const ROOT = '/home/z/my-project';
const RESUME_PDF = '/tmp/render/resume_srikant.pdf';
const SCENARIOS = [
  { rank: 1,  company: 'TaskUs',           expect: /bpo|operations|p&l|sla|workforce/i },
  { rank: 2,  company: 'Dutch',            expect: /customer|experience|cx|retention|csat/i },
  { rank: 44, company: 'Acurussolutions',  expect: /revenue|cycle|sales|commercial/i },
  { rank: 5,  company: 'Finkraft',         expect: /call center|call-center|workforce|operations/i },
];

(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  p.on('dialog', d => d.dismiss().catch(() => {}));
  await p.goto('file://' + path.resolve(ROOT + '/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await p.waitForTimeout(1000); // let pdf.js + jspdf + html2canvas CDNs load

  let pass = 0, fail = 0;
  const ok = (l, c, d) => { if (c) { pass++; } else { fail++; console.log('  ✗ ' + l + (d ? ' — ' + d : '')); } };

  // ---- upload the resume PDF ----
  console.log('\n=== uploading resume PDF ===');
  await p.setInputFiles('#resume-file', RESUME_PDF);
  // wait for extraction to fill #resume-text (pdf.js processes 11 pages)
  let extracted = '';
  for (let i = 0; i < 40; i++) {
    extracted = await p.$eval('#resume-text', e => e.value).catch(() => '');
    if (extracted && extracted.length > 200) break;
    await p.waitForTimeout(500);
  }
  console.log('extracted text length:', extracted.length, '| first line:', extracted.split('\n')[0]);
  ok('PDF extraction produced text', extracted.length > 500, extracted.length + ' chars');
  ok('extracted text has the name SRIKANT', /SRIKANT\s+KOLLU/i.test(extracted));
  ok('no "B PO" word-split artifact', !/B\s+PO\b/.test(extracted));

  // ---- CV Help: test each scenario ----
  await p.click('.tab[data-tab="cv"]');
  await p.waitForTimeout(150);
  const opts = await p.$$eval('#cv-job-select option', os => os.map(o => ({ v: o.value, t: o.textContent })));

  for (const sc of SCENARIOS) {
    const opt = opts.find(o => new RegExp(sc.company, 'i').test(o.t));
    if (!opt) { console.log('  (skip ' + sc.company + ' — not in select)'); continue; }
    await p.selectOption('#cv-job-select', opt.v);
    await p.waitForTimeout(400);
    const data = await p.evaluate(() => {
      const prev = document.querySelector('.resume-preview');
      const preview = prev ? prev.textContent.replace(/\s+/g, ' ').trim() : '';
      const lbl = document.querySelector('#bullets');
      const changes = lbl ? lbl.textContent.replace(/\s+/g, ' ').trim() : '';
      const stopNotice = document.getElementById('cv-out').textContent.includes('Resume generation stopped');
      const roleHeaders = prev ? [...prev.querySelectorAll('.resume-role-heading')].map(e => e.textContent.replace(/\s+/g,' ').trim()) : [];
      return { preview, changes, stopNotice, roleHeaders };
    });
    console.log('\n--- ' + sc.company + ' (rank ' + sc.rank + ') ---');
    console.log('role headers:', JSON.stringify(data.roleHeaders));
    ok(sc.company + ': name SRIKANT KOLLU in preview', /SRIKANT\s+KOLLU/.test(data.preview));
    ok(sc.company + ': no "Your Name"', !/Your Name/.test(data.preview));
    ok(sc.company + ': Professional Experience present', /Professional Experience/i.test(data.preview));
    ok(sc.company + ': no "could not be parsed" placeholder', !/could not be parsed into roles/i.test(data.preview));
    ok(sc.company + ': Iron Man / IML excluded', !/Iron\s*Man|IML/i.test(data.preview));
    ok(sc.company + ': integrated doc (no raw-dump)', !/paste or upload your full resume|smartFormatResume/i.test(data.preview));
    ok(sc.company + ': Changes made populated', data.changes.length > 40 && /Summary|Experience bullets/i.test(data.changes), data.changes.length + ' chars');
    ok(sc.company + ': no stop-notice (parsed OK)', !data.stopNotice);
    ok(sc.company + ': tailored summary mentions role-relevant terms', sc.expect.test(data.preview), sc.expect);
  }

  // ---- download the TaskUs PDF + check pages ----
  console.log('\n=== TaskUs PDF download ===');
  const tu = opts.find(o => /TaskUs/i.test(o.t));
  if (tu) {
    await p.selectOption('#cv-job-select', tu.v);
    await p.waitForTimeout(300);
    try {
      const [dl] = await Promise.all([
        p.waitForEvent('download', { timeout: 20000 }),
        p.click('button[onclick*="downloadResumePdf"]'),
      ]);
      const out = ROOT + '/download/Tailored_Resume_TaskUs_v14_preview.pdf';
      await dl.saveAs(out);
      const info = require('child_process').execSync('pdfinfo ' + JSON.stringify(out)).toString();
      const pages = (info.match(/Pages:\s+(\d+)/) || [])[1];
      console.log('TaskUs PDF saved:', out, '| pages:', pages);
      ok('TaskUs PDF generated + <= 6 pages', pages && Number(pages) <= 6, pages + ' pages');
    } catch (e) {
      console.log('  PDF download failed: ' + (e.message || e).slice(0, 100));
      ok('TaskUs PDF download fired', false);
    }
  }

  // ---- stop-on-failure: upload an unparseable resume ----
  console.log('\n=== stop-on-failure (garbage resume) ===');
  await p.click('.tab[data-tab="resume"]');
  await p.fill('#resume-text', 'random words with no experience section or company names at all');
  await p.click('button[onclick="analyzeResume()"]');
  await p.waitForTimeout(300);
  await p.click('.tab[data-tab="cv"]');
  await p.waitForTimeout(150);
  const realOpt = opts.find(o => o.v && o.v.length > 10) || opts[1];
  await p.selectOption('#cv-job-select', realOpt.v);
  await p.waitForTimeout(300);
  const stopped = await p.evaluate(() => document.getElementById('cv-out').textContent.includes('Resume generation stopped'));
  ok('garbage resume -> stop-notice shown', stopped);
  const noPrev = await p.evaluate(() => !document.querySelector('.resume-preview'));
  ok('garbage resume -> no preview rendered', noPrev);

  console.log('\n' + pass + '/' + (pass + fail) + ' scenario checks passed' + (errs.length ? ' | pageerrors: ' + errs.slice(0, 3) : ''));
  await b.close();
  process.exit(fail ? 1 : 0);
})();
