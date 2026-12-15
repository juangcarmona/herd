// Explicit live qualification: saves trailing JSON whitespace and activates it.
// This restarts the operator's Herd service. Never called by check.sh or fixture tests.
import assert from 'node:assert/strict';
import {writeFile,mkdir} from 'node:fs/promises';
import puppeteer from 'puppeteer';
assert.equal(process.env.HERD_VERIFY_OPERATOR_LIVE,'1','Explicit live restart authorization required.');
const origin=process.env.HERD_OPERATOR_URL;
assert(origin?.match(/^http:\/\/192\.168\.\d{1,3}\.\d{1,3}:17640$/),'Explicit private operator origin required.');
await mkdir('.state/management-previews',{recursive:true});
const browser=await puppeteer.launch({headless:true,args:['--no-sandbox']});
try {
 const page=await browser.newPage();await page.setViewport({width:1500,height:1040});
 await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:'dark'}]);
 await page.goto(origin+'/?agent=hawk',{waitUntil:'networkidle0'});
 await page.waitForFunction(()=>document.querySelector('#lint-state').textContent==='✓ Sin errores');
 const before=await page.evaluate(()=>fetch('/operator/agents/hawk').then(r=>r.json()));
 await page.click('#manifest-editor .cm-content');await page.keyboard.down('Control');await page.keyboard.press('End');await page.keyboard.up('Control');await page.keyboard.press('Enter');
 await page.waitForFunction(()=>!document.querySelector('#save').disabled);await page.click('#save');
 await page.waitForFunction(()=>!document.querySelector('#activate').disabled);
 const saved=await page.evaluate(()=>fetch('/operator/agents/hawk').then(r=>r.json()));
 assert.deepEqual(JSON.parse(saved.document.manifest),JSON.parse(before.document.manifest));
 assert.equal(saved.document.instructions,before.document.instructions);
 await page.click('#activate');
 await page.waitForFunction(()=>document.querySelector('#notice').textContent.startsWith('Definición cargada.'),{timeout:120000});
 const after=await page.evaluate(()=>fetch('/operator/agents/hawk').then(r=>r.json()));
 assert.equal(after.activeRevision,saved.revision);
 await page.screenshot({path:'.state/management-previews/live-desktop-dark.png',fullPage:true});
 await page.click('#theme');await page.screenshot({path:'.state/management-previews/live-desktop-light.png',fullPage:true});
 await page.setViewport({width:390,height:844});
 for(const theme of ['light','dark']){await page.evaluate(t=>document.documentElement.dataset.lhTheme = document.documentElement.dataset.theme = t,theme);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:`.state/management-previews/live-mobile-${theme}.png`,fullPage:true});}
 const receipt={agent:'hawk',manifestSemanticsUnchanged:true,instructionsUnchanged:true,savedRevision:saved.revision,activeRevision:after.activeRevision,operatorUiSave:true,aspireActivation:true,containerReadiness:'verify separately',timestamp:new Date().toISOString()};
 await writeFile('.state/management-live-receipt.json',JSON.stringify(receipt,null,2)+'\n');
 console.log(JSON.stringify(receipt));
}finally{await browser.close();}
