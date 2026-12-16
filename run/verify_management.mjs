import assert from 'node:assert/strict';
import {mkdir} from 'node:fs/promises';
import puppeteer from 'puppeteer';
assert.equal(process.env.HERD_OPERATOR_TEST,'1','Use the owned fixture wrapper.');
await mkdir('.state/management-previews',{recursive:true});
const browser=await puppeteer.launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined,args:['--no-sandbox']});
try {
 const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 let acceptDialog=true;page.on('dialog',dialog=>acceptDialog ? dialog.accept() : dialog.dismiss());
 await page.setViewport({width:1500,height:1040,deviceScaleFactor:1});
 await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:'dark'}]);
 await page.goto('http://127.0.0.1:17640/operator/pack#view=agents&new=1',{waitUntil:'networkidle0'});
 await page.waitForFunction(()=>document.querySelector('#title')?.textContent==='Add an agent');
 assert((await page.$eval('#instructions-editor .cm-content',e=>e.textContent)).includes('Describe this animal'));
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
  await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:theme},{name:'prefers-reduced-motion',value:'reduce'}]);
  await page.evaluate(t=>document.documentElement.dataset.lhTheme = document.documentElement.dataset.theme = t,theme);await page.setViewport({width:390,height:844,deviceScaleFactor:1});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'mobile horizontal overflow');
  await page.screenshot({path:`.state/management-previews/mobile-${theme}.png`,fullPage:true});
 }
 await page.setViewport({width:640,height:960});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'reflow overflow');
 await page.setViewport({width:390,height:844});await page.click('#add-definition');await page.type('#agent-name','albatross-observer-for-home-north');await page.waitForFunction(()=>!document.querySelector('#save').disabled);await page.click('#save');await page.waitForFunction(()=>document.querySelector('#agent-name').readOnly);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'long agent name overflow');
 // Named individuals share species and profiles, while keeping independent identity and personality.
 const fill = async (selector,value) => {await page.$eval(selector,(element,text)=>{element.value=text;element.dispatchEvent(new Event('input',{bubbles:true}));},value);};
 async function createIndividual(id,displayName,personality) {
  await page.click('#add-definition');await page.type('#agent-name',id);
  await fill('#display-name',displayName);await fill('#agent-personality',personality);
  await page.select('#agent-species','suricata');await page.select('#agent-profile','suricata:1');
  await page.waitForFunction(()=>!document.querySelector('#save').disabled);
  await page.click('#save');await page.waitForFunction(()=>document.querySelector('#notice').textContent.startsWith('Draft saved.'));
  return page.evaluate(async name=>(await fetch('/operator/agents/'+name)).json(),id);
 }
 const suri=await createIndividual('suri','Suri','Concise and curious.');
 const vigia=await createIndividual('vigia','Vigía','Patient and explanatory.');
 assert.equal(suri.persona.species,'suricata');assert.equal(vigia.persona.species,'suricata');
 assert.equal(suri.persona.displayName,'Suri');assert.equal(vigia.persona.displayName,'Vigía');
 assert.equal(suri.persona.profileVersion,1);assert.deepEqual(suri.grants,[]);assert.deepEqual(vigia.grants,[]);
 assert.notEqual(suri.name,vigia.name);
 await page.click('.profile-library > summary');
 await fill('#profile-id','home-observer');await fill('#profile-title','Home observer');await page.click('#publish-profile');
 await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('v1 published'));
 await page.click('#publish-profile');await page.waitForFunction(()=>document.querySelector('#notice').textContent.includes('v2 published'));
 await page.select('#agent-profile','home-observer:1');
 acceptDialog=false;await page.select('#agent-profile','home-observer:2');acceptDialog=true;
 assert.equal(await page.$eval('#agent-profile',e=>e.value),'home-observer:1','Cancelling profile replacement changed the draft origin');
 await page.select('#agent-profile','suricata:1');
 await page.waitForFunction(()=>document.querySelector('#lint-state').textContent==='✓ No errors');
 const unchanged=await page.evaluate(async()=>Promise.all(['suri','vigia'].map(async name=>(await fetch('/operator/agents/'+name)).json())));
 assert.equal(unchanged[0].persona.personality,'Concise and curious.');assert.equal(unchanged[1].persona.profileId,'suricata');
 await page.click('.profile-library > summary');
 await page.click('#archive-agent');await page.waitForFunction(()=>document.querySelector('#notice').textContent.startsWith('Individual archived.'));
 assert.equal(await page.$eval('#save',e=>e.disabled),true);assert.equal(await page.$eval('#activate',e=>e.disabled),true);
 await page.reload({waitUntil:'networkidle0'});await page.waitForFunction(()=>document.querySelector('#archive-agent')?.textContent==='Restore individual');
 await page.click('#archive-agent');await page.waitForFunction(()=>document.querySelector('#notice').textContent==='Individual restored.');
 await fill('#display-name','Vigía Home');await page.waitForFunction(()=>!document.querySelector('#save').disabled);await page.click('#save');
 await page.waitForFunction(()=>document.querySelector('#notice').textContent.startsWith('Draft saved.'));
 const renamed=await page.evaluate(async()=>(await fetch('/operator/agents/vigia')).json());
 assert.equal(renamed.name,'vigia');assert.equal(renamed.persona.displayName,'Vigía Home');
 for(const theme of ['light','dark']) {
  await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:theme},{name:'prefers-reduced-motion',value:'reduce'}]);
  await page.evaluate(t=>document.documentElement.dataset.lhTheme=document.documentElement.dataset.theme=t,theme);
  await page.setViewport({width:1500,height:1040});await page.screenshot({path:`.state/management-previews/individual-desktop-${theme}.png`,fullPage:true});
  await page.setViewport({width:390,height:844});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'individual editor mobile overflow');
  await page.screenshot({path:`.state/management-previews/individual-mobile-${theme}.png`,fullPage:true});
 }
 await page.click('#navigation-toggle');await page.click('[data-nav="agents"]');await page.waitForSelector('.agent-card a[href*="agent=suri"]');
 assert.equal(await page.$eval('.agent-card a[href*="agent=suri"]',e=>e.textContent),'Suri');
 assert((await page.$eval('.agent-card a[href*="agent=suri"]',e=>e.closest('article').querySelector('img').src)).endsWith('/suricata.svg'));
 await page.screenshot({path:'.state/management-previews/same-species-individuals.png',fullPage:true});
 console.log('PASS: named same-species individuals, profile versions, independent grants, stable ID rename, archive/restore and responsive portraits.');
 assert.deepEqual(errors,[]);console.log('PASS: operator editor creation, JSON lint, persistence, keyboard file tabs, conflict recovery and light/dark desktop/mobile/reflow.');
}finally{await browser.close();}
