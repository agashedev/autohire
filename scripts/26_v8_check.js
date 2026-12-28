// v8 verification — greeting, Candidate→active-name, data-notes, moving genie
// (draggable + section guide + Why-this-job + read-aloud), live-indicator, profile note.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR:' + e.message));
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto('file://' + path.resolve('/home/z/my-project/download/AutoHire.html'), { waitUntil: 'networkidle' });
  await page.waitForTimeout(250);
  const log = [];
  const ok = (n, v) => log.push(`${v ? '✓' : '✗'} ${n}`);

  // 1. greeting (built-in Srikant)
  const greet = await page.$eval('#greeting', e => e.textContent).catch(() => '');
  ok('Greeting shows "Hello, Srikant!" (built-in)', /Hello,\s*Srikant/i.test(greet));

  // 2. first job card has no impersonal "Candidate"/"candidate"
  const card = await page.$('#job-list > div');
  const cardTxt = card ? await card.evaluate(e => e.textContent) : '';
  ok('Job card uses the active name, no "Candidate"/"candidate"', !/candidate/i.test(cardTxt));
  ok('Job card names Srikant (built-in profile)', /Srikant/.test(cardTxt));

  // 3. data-notes appear on at least one job (Dutch = no brief)
  const notesCount = await page.$$eval('#job-list .data-notes', els => els.length);
  ok('Data-notes shown on jobs missing research (>=1)', notesCount >= 1);
  const dutchNote = await page.$$eval('#job-list .data-notes', els => els.some(e => /sourced via/i.test(e.textContent)));
  ok('Data-notes explain sourcing (e.g. "sourced via Lever")', dutchNote);

  // 4. moving genie: orb present + opens chat card on tap
  ok('Genie orb present', !!(await page.$('#genie-orb')));
  await page.click('#genie-orb');
  await page.waitForTimeout(150);
  ok('Tapping orb opens the chat card', await page.$eval('#genie-card', e => e.classList.contains('show')));
  ok('Genie greets by name on open', /Srikant/i.test(await page.$eval('#gc-msgs', e => e.textContent)));

  // 5. DATA question → real answer from the brief (NOT a prompt). This is the core point-1 fix.
  await page.fill('#gc-input', 'what kind of company is TaskUs?');
  await page.press('#gc-input', 'Enter');
  await page.waitForTimeout(250);
  const q1 = await page.$eval('#gc-msgs', e => e.textContent);
  ok('Data question "what kind of company is TaskUs?" → real answer (brief)', /What they do|confirmed about them|Glassdoor|AmbitionBox|sourced via/i.test(q1));
  ok('Data question does NOT return prompt-assembly', !/MY RESUME/.test(q1));

  // 6. typed question "why <company>?" → analysis summary (no chips; user types the company)
  await page.click('.tab[data-tab="jobs"]');
  await page.waitForTimeout(100);
  const firstCard = await page.$('#job-list > div.job.eligible');
  if (firstCard) {
    const rank = await firstCard.evaluate(e => e.id.replace('card-', ''));
    const coName = await firstCard.evaluate(e => e.querySelector('.co')?.textContent?.trim() || '');
    await page.click(`#card-${rank} .job-head`);
    await page.waitForTimeout(120);
    await page.evaluate(() => genieOpen()); await page.waitForTimeout(120);
    await page.fill('#gc-input', `why ${coName}?`);
    await page.press('#gc-input', 'Enter');
    await page.waitForTimeout(250);
    const why = await page.$$eval('#gc-msgs .gc-bubble.genie', els => els.length ? els[els.length-1].textContent : '');
    ok('"why <company>?" produces an analysis summary (rank + score)', /#\d/.test(why) && /\/100/.test(why));
  } else { ok('Eligible card found to test why-this-job', false); }

  // 7. read-aloud header button clickable without error
  let readOk = true;
  try { await page.click('#genie-card .gc-btn[onclick="genieReadAloud()"]'); await page.waitForTimeout(100); }
  catch (e) { readOk = false; }
  ok('Read-aloud button clickable without error', readOk);

  // 8. ✕ on the card closes it (point 4 fix) — orb returns
  await page.click('#genie-card .gc-btn[onclick="genieClose()"]');
  await page.waitForTimeout(120);
  ok('✕ closes the chat card', !await page.$eval('#genie-card', e => e.classList.contains('show')));
  ok('Orb visible again after ✕', await page.$eval('#genie-orb', e => getComputedStyle(e).display !== 'none'));

  // 9. drag the orb — position changes
  const before = await page.$eval('#genie-orb', e => ({ l: e.style.left, t: e.style.top }));
  const orbBox = await page.$eval('#genie-orb', e => e.getBoundingClientRect());
  await page.mouse.move(orbBox.x + 20, orbBox.y + 10);
  await page.mouse.down();
  await page.mouse.move(orbBox.x + 60, orbBox.y + 60, { steps: 6 });
  await page.mouse.up();
  await page.waitForTimeout(80);
  const after = await page.$eval('#genie-orb', e => ({ l: e.style.left, t: e.style.top }));
  ok('Genie orb is draggable (position changes)', (after.l && after.l !== before.l) || (after.t && after.t !== before.t));

  // 10. fully hide (orb ✕ badge) → recall button
  await page.evaluate(() => genieHide());
  await page.waitForTimeout(60);
  const orbHidden = await page.$eval('#genie-orb', e => getComputedStyle(e).display);
  const recallShown = await page.$eval('#genie-recall', e => e.classList.contains('show'));
  ok('Genie fully hides + recall button appears', orbHidden === 'none' && recallShown);

  // 10. live-indicator renders (Offline in file:// mode) + auto-interval select present
  const live = await page.$eval('#live-indicator .t', e => e.textContent).catch(() => '');
  ok('Live indicator renders (Offline in file:// mode)', /Offline|Live|Checking/i.test(live));
  ok('Auto-interval select present', !!(await page.$('#auto-interval')));

  // 11. upload Ishu → greeting + card name switch to Ishu; profile note appears
  await page.click('.tab[data-tab="resume"]');
  await page.fill('#resume-text', "Ishu Rustagi\nSummary: 12+ years in customer experience operations.\nSkills: BPO, SLA, workforce planning, CSAT, dialer, quality, P&L, Six Sigma.");
  await page.click('button[onclick="analyzeResume()"]');
  await page.waitForTimeout(250);
  const greet2 = await page.$eval('#greeting', e => e.textContent);
  ok('Greeting switches to "Hello, Ishu!" after upload', /Hello,\s*Ishu/i.test(greet2));
  await page.click('.tab[data-tab="jobs"]');
  await page.waitForTimeout(150);
  const card2 = await page.$('#job-list div.job');
  const card2Txt = card2 ? await card2.evaluate(e => e.textContent) : '';
  ok('Job card no longer names Srikant when Ishu is active (no misattribution)', !/Srikant/.test(card2Txt));
  ok('Profile transparency note appears for non-Srikant resume', await page.$$eval('#job-list .notice', els => els.some(e => /built-in reference profile|not evaluated|reference-profile/i.test(e.textContent))));

  // errors
  const serious = errors.filter(e => !e.includes('favicon') && !e.includes('pdf.worker') && !e.includes('net::ERR') && !e.includes('SpeechRecognition'));
  ok(`No serious page errors (${serious.length})`, serious.length === 0);

  console.log(log.join('\n'));
  const p = log.filter(l => l.startsWith('✓')).length;
  console.log(`\n${p}/${log.length} v8 checks passed`);
  if (serious.length) console.log('Errors:\n' + serious.slice(0, 4).join('\n'));
  await browser.close();
  process.exit(p === log.length ? 0 : 1);
})();
