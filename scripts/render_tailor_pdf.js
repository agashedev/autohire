// Generate the real tailored-resume PDF the user would download from the tool
// (via the browser's jsPDF Download PDF button), so the user can see the fixed
// ~2-page format firsthand. Uses Srikant's 6-role resume with the name swapped
// to RAHUL (activeIsOwn=false -> clientTailorResume path, the user's case).
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const resume = fs.readFileSync('/home/z/my-project/data/resume_srikant.txt', 'utf8')
    .replace(/SRIKANT KOLLU/g, 'RAHUL SHARMA');
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage();
  await p.goto('file://' + path.resolve('/home/z/my-project/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await p.waitForTimeout(1200); // let the jsPDF CDN script load
  await p.click('.tab[data-tab="resume"]');
  await p.fill('#resume-text', resume);
  await p.click('button[onclick="analyzeResume()"]');
  await p.waitForTimeout(400);
  await p.click('.tab[data-tab="cv"]');
  await p.waitForTimeout(150);
  const opts = await p.$$eval('#cv-job-select option', os => os.map(o => ({ v: o.value, t: o.textContent })));
  const wns = opts.find(o => /wns/i.test(o.t));
  if (!wns) throw new Error('WNS option not found');
  await p.selectOption('#cv-job-select', wns.v);
  await p.waitForTimeout(300);

  // dismiss any alert (e.g. "PDF library not loaded") so it doesn't block
  p.on('dialog', d => d.dismiss().catch(() => {}));

  const out = '/home/z/my-project/download/Tailored_Resume_WNS_v14_preview.pdf';
  let saved = false;
  try {
    const [dl] = await Promise.all([
      p.waitForEvent('download', { timeout: 8000 }),
      p.click('button[onclick*="downloadResumePdf"]'),
    ]);
    await dl.saveAs(out);
    saved = true;
    console.log('PDF saved via jsPDF:', out);
  } catch (e) {
    console.log('jsPDF download did not fire (' + (e.message || e).slice(0, 80) + ') — falling back to HTML->soffice render');
  }
  await b.close();
  if (!saved) process.exit(2);
})();
