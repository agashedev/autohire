// Focused check for the v14 tailored-resume fix. Uploads Srikant's real 6-role
// resume (name swapped to RAHUL so activeIsOwn=false, mirroring the user's case
// where the uploaded resume isn't detected as the built-in profile), selects the
// WNS job in CV Help, and confirms: the section is now "Changes made" (not
// "Suggested resume bullets"), the changes list is populated, and the tailored
// resume preview is clean (parsed name, targeted summary, Professional Experience,
// no raw dump / "Your Name").
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const resume = fs.readFileSync('/home/z/my-project/data/resume_srikant.txt', 'utf8')
    .replace(/SRIKANT KOLLU/g, 'RAHUL SHARMA');
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve('/home/z/my-project/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await p.waitForTimeout(400);
  // upload the resume
  await p.click('.tab[data-tab="resume"]');
  await p.fill('#resume-text', resume);
  await p.click('button[onclick="analyzeResume()"]');
  await p.waitForTimeout(400);
  // CV Help tab + select WNS
  await p.click('.tab[data-tab="cv"]');
  await p.waitForTimeout(100);
  const opts = await p.$$eval('#cv-job-select option', os => os.map(o => ({ v: o.value, t: o.textContent })));
  const wns = opts.find(o => /wns/i.test(o.t));
  if (!wns) throw new Error('WNS option not found in #cv-job-select');
  await p.selectOption('#cv-job-select', wns.v);
  await p.waitForTimeout(300);

  const data = await p.evaluate(() => {
    const bEl = document.getElementById('bullets');
    const lbl = bEl ? (bEl.previousElementSibling ? bEl.previousElementSibling.textContent.replace(/\s+/g, ' ').trim() : '') : '';
    const body = bEl ? bEl.textContent.replace(/\s+/g, ' ').trim() : '';
    const prev = document.querySelector('.resume-preview');
    const preview = prev ? prev.textContent.replace(/\s+/g, ' ').trim() : '';
    // count role bullet lines in the preview (lines starting with "- " after a role)
    const roleLines = prev ? (prev.innerHTML.match(/<li>/g) || []).length : 0;
    return { lbl, body, preview, roleLines };
  });

  let pass = 0, fail = 0;
  const ok = (l, c, d) => { if (c) { pass++; console.log('  ✓ ' + l + (d ? ' — ' + d : '')); } else { fail++; console.log('  ✗ ' + l + (d ? ' — ' + d : '')); } };

  console.log('section label :', JSON.stringify(data.lbl));
  console.log('changes body  :', data.body.slice(0, 220) + (data.body.length > 220 ? '…' : ''));
  console.log('preview head  :', data.preview.slice(0, 180) + '…');
  console.log('preview len   :', data.preview.length, 'chars');

  ok('section label is "Changes made" (not "Suggested resume bullets")', /Changes made/i.test(data.lbl) && !/Suggested resume bullets/i.test(data.lbl), JSON.stringify(data.lbl));
  ok('changes list is populated (not the fallback)', data.body.length > 40 && !/No automatic changes/i.test(data.body), data.body.length + ' chars');
  ok('changes mention "Summary"', /Summary/i.test(data.body));
  ok('changes mention "Experience bullets"', /Experience bullets/i.test(data.body));
  ok('changes mention competencies or gaps', /competenc|gap/i.test(data.body));
  ok('preview shows parsed name (RAHUL SHARMA)', /RAHUL SHARMA/.test(data.preview));
  ok('preview does NOT show "Your Name"', !/Your Name/.test(data.preview));
  ok('preview has targeted PROFESSIONAL SUMMARY', /PROFESSIONAL SUMMARY \(targeted for/i.test(data.preview));
  ok('preview has Professional Experience section', /Professional Experience/i.test(data.preview));
  ok('no raw-dump placeholder in preview', !/smartFormatResume|paste or upload your full resume|could not be parsed into roles/i.test(data.preview));
  ok('preview is concise (~2 pages, < 9000 chars)', data.preview.length < 9000, data.preview.length + ' chars');
  ok('at least 4 roles rendered in preview', (data.preview.match(/—/g) || []).length >= 4 || data.roleLines >= 8, data.roleLines + ' <li> bullets');

  console.log('\n' + pass + '/' + (pass + fail) + ' Changes-made checks passed' + (errs.length ? ' | pageerrors: ' + errs.slice(0, 3) : ''));
  await b.close();
  process.exit(fail ? 1 : 0);
})();
