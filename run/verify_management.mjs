import assert from 'node:assert/strict';
import {mkdir} from 'node:fs/promises';
import puppeteer from 'puppeteer';
assert.equal(process.env.HERD_OPERATOR_TEST,'1','Use the owned fixture wrapper.');
await mkdir('.state/management-previews',{recursive:true});
const browser=await puppeteer.launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined,args:['--no-sandbox']});
try {
 const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 page.on('dialog',dialog=>dialog.accept());
 await page.setViewport({width:1500,height:1040,deviceScaleFactor:1});
 await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:'dark'}]);
 await page.goto('http://127.0.0.1:17640/?agent=suricata',{waitUntil:'networkidle0'});
 await page.waitForFunction(()=>document.querySelector('#lint-state').textContent==='✓ No errors');
 assert.equal(await page.$eval('#agent-name',e=>e.value),'suricata');
 assert.equal(await page.$eval('#save',e=>e.disabled),true);
 assert.equal(await page.$eval('#activate',e=>e.disabled),true);
 assert((await page.$$('.cm-line')).length>10);
 await page.screenshot({path:'.state/management-previews/desktop-dark.png',fullPage:true});
 // Actual creation through the UI, typed JSON syntax failure and recovery, then persisted draft.
 await page.click('#add-definition');await page.type('#agent-name','falcon');
 await page.waitForFunction(()=>document.querySelector('#lint-state').textContent==='✓ No errors');
 await page.click('#tab-manifest');await page.click('#manifest-editor .cm-content');
 await page.keyboard.down('Control');await page.keyboard.press('Home');await page.keyboard.up('Control');await page.keyboard.type('!');
 await page.waitForFunction(()=>document.querySelector('#lint-state').textContent==='Review the errors');
 assert.equal(await page.$eval('#save',e=>e.disabled),true);
 await page.screenshot({path:'.state/management-previews/syntax-errors-dark.png',fullPage:true});
 await page.keyboard.press('Backspace');
 await page.waitForFunction(()=>!document.querySelector('#save').disabled);
 await page.click('#save');await page.waitForFunction(()=>document.querySelector('#notice').textContent.startsWith('Draft saved.'));
 assert.equal(await page.$eval('#agent-name',e=>e.readOnly),true);
 assert((await page.$eval('#grants',e=>e.textContent)).includes('No grants'));
 await page.click('[data-nav="agents"]');
 await page.waitForSelector('.agent-card a[href*="agent=falcon"]');
 await page.click('.agent-card a[href*="agent=falcon"]');
 await page.waitForSelector('#agent-detail:not([hidden])');
 await page.click('#agent-detail a[href*="edit=1"]');
 await page.waitForFunction(()=>!document.querySelector('#definitions').hidden);
 await page.reload({waitUntil:'networkidle0'});await page.waitForFunction(()=>document.querySelector('#agent-name').value==='falcon');
 assert.equal(await page.$eval('#saved-state',e=>e.textContent),'Draft saved');
 // Keyboard file navigation and failed-save recovery keep the actual instructions.
 await page.focus('#tab-manifest');await page.keyboard.press('ArrowRight');
 assert.equal(await page.$eval('#tab-instructions',e=>e.getAttribute('aria-selected')),'true');
 await page.click('#instructions-editor .cm-content');await page.keyboard.down('Control');await page.keyboard.press('End');await page.keyboard.up('Control');await page.keyboard.type('\nEvidence test.');
 await page.waitForFunction(()=>!document.querySelector('#save').disabled);
 let fail=true;await page.setRequestInterception(true);page.on('request',req=>{
  if(fail&&req.method()==='POST'&&req.url().endsWith('/operator/agents/falcon')){fail=false;req.respond({status:409,contentType:'application/json',body:JSON.stringify({error:'Conflicto de revisión de prueba.'})});}else req.continue();
 });
 await page.click('#save');await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('Conflicto'));
 assert((await page.$eval('#instructions-editor .cm-content',e=>e.textContent)).includes('Evidence test.'));
 assert.equal(await page.$eval('#saved-state',e=>e.textContent),'Unsaved changes');
 await page.click('#save');await page.waitForFunction(()=>document.querySelector('#notice').textContent.startsWith('Draft saved.'));
 await page.click('#theme');await page.click('#tab-manifest');
 await page.screenshot({path:'.state/management-previews/desktop-light.png',fullPage:true});
 for(const theme of ['light','dark']){
  await page.evaluate(t=>document.documentElement.dataset.lhTheme = document.documentElement.dataset.theme = t,theme);await page.setViewport({width:390,height:844,deviceScaleFactor:1});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'mobile horizontal overflow');
  await page.screenshot({path:`.state/management-previews/mobile-${theme}.png`,fullPage:true});
 }
 await page.setViewport({width:640,height:960});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'reflow overflow');
 await page.setViewport({width:390,height:844});await page.click('#add-definition');await page.type('#agent-name','albatross-observer-for-home-north');await page.waitForFunction(()=>!document.querySelector('#save').disabled);await page.click('#save');await page.waitForFunction(()=>document.querySelector('#agent-name').readOnly);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'long agent name overflow');
 assert.deepEqual(errors,[]);console.log('PASS: operator editor creation, JSON lint, persistence, keyboard file tabs, conflict recovery and light/dark desktop/mobile/reflow.');
}finally{await browser.close();}
