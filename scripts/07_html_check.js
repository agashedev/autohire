// Render AutoHire.html at desktop + mobile widths, detect horizontal overflow.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch();
  const fileUrl = 'file://' + path.resolve('/home/z/my-project/download/AutoHire.html');
  const results = [];
  for (const [label, w, h] of [['desktop', 1280, 900], ['mobile-375', 375, 812]]) {
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    await page.goto(fileUrl, { waitUntil: 'networkidle' });
    await page.waitForTimeout(300);
    // expand the first eligible job card so we check the detail layout too
    await page.evaluate(() => {
      const head = document.querySelector('.job .job-head');
      if (head) head.click();
    });
    await page.waitForTimeout(200);
    const overflow = await page.evaluate(() => ({
      bodyScrollW: document.body.scrollWidth,
      docElScrollW: document.documentElement.scrollWidth,
      innerW: window.innerWidth,
      hasHorizontalScroll: document.documentElement.scrollWidth > window.innerWidth + 2,
    }));
    const stats = await page.evaluate(() => ({
      jobCards: document.querySelectorAll('.job').length,
      statBoxes: document.querySelectorAll('.stat').length,
      chips: document.querySelectorAll('.chip').length,
      title: document.querySelector('header.topbar h1')?.textContent,
      firstJobCompany: document.querySelector('.job .c')?.textContent,
    }));
    await page.screenshot({ path: `/tmp/render/html_${label}.png`, fullPage: false });
    results.push({ label, w, h, overflow, stats });
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(results, null, 2));
})();
