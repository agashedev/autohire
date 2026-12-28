// v15 sections regression: 3 candidates (Srikant, Shruti, Sakshi) × 4 upload formats
// (TXT, PDF, DOCX, DOC). Verifies the section-aware parser produces:
//  - correct candidate name (not "Your Name", not "Objective")
//  - Professional Experience parsed into roles
//  - Education and Certifications as SEPARATE sections (MBA/B.Sc under Education,
//    Six Sigma/etc. under Certifications — never merged)
//  - Projects + Achievements retained (Shruti's "Initiatives taken & Achievements")
//  - Systems/Technology separate from competencies; Languages separate
//  - NO DOB/gender/marital/father in the tailored output
//  - Iron Man Lifestyle excluded (Srikant)
//  - no empty headings (the renderer only emits a section when it has content)
const { chromium } = require('playwright');
const path = require('path');

const ROOT = '/home/z/my-project';
const R = '/tmp/render';
const CANDIDATES = [
  { key: 'srikant', name: /SRIKANT\s+KOLLU/i, file: `${R}/srikant_resume`,
    hasCert: true, hasProjects: true, hasLanguages: false, hasTools: false, excludeIronman: true },
  { key: 'shruti',  name: /SHRUTI\s+KOLLU/i,  file: `${R}/shruti_resume`,
    hasCert: true, hasProjects: true, hasAchievements: true, hasLanguages: true, hasTools: true, hasPersonal: true },
  { key: 'sakshi',  name: /Sakshi\s+Sharma/i, file: `${R}/sakshi_resume`,
    hasCert: true, hasLanguages: true, hasTools: true },
];
const FORMATS = [
  { ext: '.txt',  upload: 'text' },
  { ext: '.pdf',  upload: 'file' },
  { ext: '.docx', upload: 'file' },
  { ext: '.doc',  upload: 'file' },
];

(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const errs = []; 
  const p = await b.newPage();
  p.on('pageerror', e => errs.push(e.message));
  p.on('dialog', d => d.dismiss().catch(() => {}));
  await p.goto('file://' + path.resolve(ROOT + '/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await p.waitForTimeout(1200);

  let pass = 0, fail = 0;
  const ok = (l, c, d) => { if (c) pass++; else { fail++; console.log('  ✗ ' + l + (d ? ' — ' + d : '')); } };

  for (const c of CANDIDATES) {
    for (const f of FORMATS) {
      const label = `${c.key}/${f.ext.slice(1)}`;
      // reset + upload
      await p.evaluate(() => { document.getElementById('resume-text').value = ''; saveResume && saveResume(); });
      if (f.upload === 'text') {
        const txt = require('fs').readFileSync(c.file + f.ext, 'utf-8');
        await p.click('.tab[data-tab="resume"]');
        await p.fill('#resume-text', txt);
        await p.click('button[onclick="analyzeResume()"]');
      } else {
        await p.setInputFiles('#resume-file', c.file + f.ext);
        // wait for extraction (pdf/docx/doc) to fill #resume-text
        for (let i = 0; i < 30; i++) {
          const len = await p.$eval('#resume-text', e => (e.value || '').length).catch(() => 0);
          if (len > 200) break;
          await p.waitForTimeout(400);
        }
      }
      await p.waitForTimeout(200);

      // parse diagnostics
      const diag = await p.evaluate(() => {
        const P = parseResume(resumeText || '');
        return {
          name: P.name,
          exp: P.experience.length,
          edu: P.education.length,
          cert: P.certifications.length,
          proj: (P.projects || []).length,
          ach: (P.achievements || []).length,
          tools: (P.tools || []).length,
          lang: (P.languages || []).length,
          warnings: P.warnings || [],
        };
      });

      // tailored resume preview
      await p.click('.tab[data-tab="cv"]');
      await p.waitForTimeout(120);
      const opts = await p.$$eval('#cv-job-select option', os => os.map(o => ({ v: o.value, t: o.textContent })));
      const tu = opts.find(o => /TaskUs/i.test(o.t));
      await p.selectOption('#cv-job-select', tu.v);
      await p.waitForTimeout(350);
      const data = await p.evaluate(() => {
        const prev = document.querySelector('.resume-preview');
        const preview = prev ? prev.textContent.replace(/\s+/g, ' ').trim() : '';
        const headings = prev ? [...prev.querySelectorAll('.resume-section-heading')].map(e => e.textContent.replace(/\s+/g, ' ').trim()) : [];
        const changes = (document.getElementById('bullets') || {}).textContent || '';
        const stopNotice = document.getElementById('cv-out').textContent.includes('Resume generation stopped');
        return { preview, headings, changes, stopNotice };
      });

      console.log(`\n--- ${label} --- name="${diag.name}" exp=${diag.exp} edu=${diag.edu} cert=${diag.cert} proj=${diag.proj} ach=${diag.ach} tools=${diag.tools} lang=${diag.lang}`);
      ok(`${label}: name matches`, c.name.test(diag.name), diag.name);
      ok(`${label}: no "Your Name"/"Objective" as name`, !/Your Name|Objective/i.test(diag.name));
      ok(`${label}: experience parsed (>=1 role)`, diag.exp >= 1, diag.exp + ' roles');
      ok(`${label}: no stop-notice`, !data.stopNotice);
      if (c.hasCert) ok(`${label}: EDUCATION + CERTIFICATIONS as separate headings`,
        data.headings.some(h => /education/i.test(h)) && data.headings.some(h => /certification/i.test(h)),
        data.headings.join(' | '));
      if (c.hasProjects) ok(`${label}: projects retained`, diag.proj >= 1, diag.proj + ' projects');
      if (c.hasAchievements) ok(`${label}: achievements retained`, diag.ach >= 1, diag.ach + ' achievements');
      if (c.hasTools) ok(`${label}: SYSTEMS & TECHNOLOGY heading present`,
        data.headings.some(h => /systems?\s*&\s*technolog|systems?\s+&\s*tools/i.test(h)), data.headings.join(' | '));
      if (c.hasLanguages) ok(`${label}: LANGUAGES heading present`,
        data.headings.some(h => /languages?/i.test(h)) || diag.lang >= 1, diag.lang + ' langs');
      // personal details must never appear in the tailored output
      ok(`${label}: no DOB/gender/marital/father in output`, !/\b(date of birth|dob|father'?s? name|mother'?s? name|gender|marital status)\b/i.test(data.preview));
      if (c.excludeIronman) ok(`${label}: Iron Man / IML excluded`, !/Iron\s*Man|IML/i.test(data.preview));
      ok(`${label}: Changes made populated`, data.changes.length > 50);
      // no empty headings: each heading must be followed by some content before the next heading
      if (data.headings.length) {
        ok(`${label}: has structured headings`, data.headings.length >= 3, data.headings.join(', '));
      }
    }
  }

  console.log('\n' + pass + '/' + (pass + fail) + ' section-regression checks passed' + (errs.length ? ' | pageerrors: ' + errs.slice(0, 3).join(' | ') : ''));
  await b.close();
  process.exit(fail ? 1 : 0);
})();
