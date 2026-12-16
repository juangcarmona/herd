import assert from 'node:assert/strict';
import {mkdir} from 'node:fs/promises';
import puppeteer from 'puppeteer';
const url=process.env.HERD_UI_URL;
assert(url?.startsWith('http://127.0.0.1:'), 'Use the owned fake-inference container fixture.');
await mkdir('.state/console-previews',{recursive:true});
const browser=await puppeteer.launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined,args:['--no-sandbox']});
try {
 const page=await browser.newPage();const errors=[];page.on('pageerror',error=>errors.push(error.message));
 await page.setViewport({width:1500,height:1040,deviceScaleFactor:1});
 await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:'dark'}]);
 await page.goto(url,{waitUntil:'networkidle0'});
 await page.waitForFunction(()=>document.querySelector('#name').textContent==='Hawk' && document.querySelector('#tokens').textContent!=='—');
 assert.equal(await page.$eval('#tokens',e=>e.textContent),'60');
 assert.equal(await page.$eval('#agents',e=>e.querySelectorAll('a').length),Number(process.env.HERD_EXPECTED_AGENT_COUNT || 4));
 assert.equal(await page.$eval('#status',e=>e.textContent),'Connected');
 await page.click('.suggestion'); assert(await page.$eval('#message',e=>e.value.length>0));
 // The first failure must leave the draft available for retry.
 let fail=true;await page.setRequestInterception(true);
 page.on('request',request=>{if(fail&&request.url().endsWith('/api/chat')){fail=false;request.respond({status:503,contentType:'application/json',body:JSON.stringify({error:'Synthetic failure. You can retry.'})});}else request.continue();});
 await page.click('#send');await page.waitForSelector('.error-message');
 assert(await page.$eval('#message',e=>e.value.length>0));
 await page.click('#send');await page.waitForSelector('.message.assistant',{timeout:30000});
 assert(await page.$('.message-content table'));
 assert(await page.$('.message-content pre'));
 assert.equal(await page.evaluate(()=>Boolean(window.__injected)),false);
 assert.equal(await page.$('.message-content img'),null);
 await page.waitForFunction(()=>!document.querySelector('#send').disabled);
 assert.equal(await page.$eval('#message',e=>e.value),'');
 assert(await page.$('.history-item'));
 await page.screenshot({path:'.state/console-previews/desktop-dark.png',fullPage:true});
 await page.click('#tab-chat');await page.focus('#tab-chat');await page.keyboard.press('ArrowRight');
 assert.equal(await page.$eval('#tab-runs',e=>e.getAttribute('aria-selected')),'true');
 await page.click('#runs .run-button');assert.equal(await page.$eval('#selection',e=>e.hidden),false);
 await page.screenshot({path:'.state/console-previews/runs-dark.png',fullPage:true});
 await page.click('#tab-capabilities');assert(await page.$('.capability'));
 await page.click('#theme');await page.click('#tab-chat');
 await page.screenshot({path:'.state/console-previews/desktop-light.png',fullPage:true});
 await page.reload({waitUntil:'networkidle0'});await page.waitForSelector('.history-item');
 const historyItem=await page.$('.history-item');
 await historyItem.evaluate(node=>node.scrollIntoView({block:'center'}));
 assert(await historyItem.evaluate(node=>{const r=node.getBoundingClientRect();return node.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));}),
  'History must receive pointer events when the agent directory grows.');
 await page.click('.history-item');await page.waitForSelector('.message.assistant');
 assert(await page.$('.message-content table'),'The retained response must load from server history.');
 for(const theme of ['light','dark']){
   if(await page.evaluate(()=>document.documentElement.dataset.theme)!==theme)await page.click('#theme');
   await page.setViewport({width:390,height:844,deviceScaleFactor:1});
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   await page.screenshot({path:`.state/console-previews/mobile-${theme}.png`,fullPage:true});
   await page.click('#inspector-toggle');assert.equal(await page.$eval('.inspector',e=>getComputedStyle(e).display),'block');
   await page.screenshot({path:`.state/console-previews/mobile-telemetry-${theme}.png`,fullPage:true});
   await page.click('#inspector-toggle');await page.click('#menu-toggle');assert.equal(await page.$eval('.sidebar',e=>getComputedStyle(e).display),'flex');
   await page.click('#menu-toggle');
 }
 await page.setViewport({width:640,height:900});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({renderedThemes:['dark','light'],viewports:[1500,390,640],realContainerApi:true,fakeInference:true,scriptErrors:errors,markdownSafe:true,failedDraftPreserved:true,keyboardTabs:true,sessionQueriesRestored:true,runInspection:true}));
} finally {await browser.close();}
