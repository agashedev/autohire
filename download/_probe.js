const { chromium } = require('playwright'); const fs=require('fs'); const path=require('path');
(async()=>{
  const b = await chromium.launch({args:['--no-sandbox']});
  const p = await b.newPage(); const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  await p.goto('file://'+path.resolve('download/AutoHire.html'),{waitUntil:'load'}); await p.waitForTimeout(800);
  const txt = fs.readFileSync(process.argv[2],'utf8');
  const out = await p.evaluate((t)=>{ const r=parseResume(t); return {name:r.name, exp:r.experience.length, warnings:r.warnings, sample:r.experience.slice(0,3).map(e=>[e.company,e.position,e.dates,e.bullets.length]), sections:Object.keys(r)}; }, txt);
  console.log(JSON.stringify(out,null,1).slice(0,1800)); console.log('pageerrors',errs.slice(0,3));
  await b.close();
})().catch(e=>{console.log('ERR',e.message.slice(0,300))});
