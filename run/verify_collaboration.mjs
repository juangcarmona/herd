import assert from 'node:assert/strict';
import {mkdir} from 'node:fs/promises';
import puppeteer from 'puppeteer';
import {verifyTextSize} from './verify_text_size.mjs';

const url = process.env.HERD_OPERATOR_URL || process.argv[2];
assert(url && new URL(url).hostname === '127.0.0.1', 'Use the owned loopback collaboration fixture.');
await mkdir('.state/collaboration-previews', {recursive: true});
const browser = await puppeteer.launch({headless: true, executablePath: process.env.PUPPETEER_EXECUTABLE_PATH || undefined, args: ['--no-sandbox']});
try {
  const page = await browser.newPage(), errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.setViewport({width: 1500, height: 1100, deviceScaleFactor: 1});
  await page.emulateMediaFeatures([{name: 'prefers-color-scheme', value: 'dark'}]);
  let availability = {enabled: false, ready: false, code: 'collaboration-disabled'}, blockedPosts = 0;
  await page.setRequestInterception(true);
  const availabilityRequest = request => {
    if (new URL(request.url()).pathname === '/operator/conversations/status' && availability) {
      request.respond({status: 200, contentType: 'application/json', body: JSON.stringify(availability)});
    } else {
      if (request.method() === 'POST' && new URL(request.url()).pathname === '/operator/conversations') blockedPosts++;
      request.continue();
    }
  };
  page.on('request', availabilityRequest);
  await page.goto(url+'#view=activity', {waitUntil: 'networkidle0'});
  await page.waitForFunction(() => document.querySelector('#collaboration-state').textContent.includes('disabled'));
  assert.equal(await page.$eval('#investigation-send', element => element.disabled), true);
  assert.match(await page.$eval('#investigations-title', element => element.textContent), /activity/i);
  assert.match(await page.$eval('#question-help', element => element.textContent), /Shepherd/);
  await page.$eval('#question-composer',node=>node.open=true);
  await page.type('#investigation-question', 'Preserve this question while the service is disabled.');
  await page.$eval('#investigation-form', element => element.requestSubmit());
  assert.equal(blockedPosts, 0, 'Disabled collaboration cannot submit even through the form API.');
  for (const theme of ['dark', 'light']) {
    await page.setViewport({width: 390, height: 844});
    await page.evaluate(value => {document.documentElement.dataset.lhTheme = document.documentElement.dataset.theme = value;}, theme);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    await page.screenshot({path: `.state/collaboration-previews/disabled-390-${theme}.png`, fullPage: true});
  }
  availability = {enabled: true, ready: false, code: 'communication-denied'};
  await page.click('#refresh-investigations');
  await page.waitForFunction(() => document.querySelector('#collaboration-state').textContent.includes('permission'));
  assert.equal(await page.$eval('#investigation-send', element => element.disabled), true);
  assert.equal(await page.$eval('#investigation-question', element => element.value), 'Preserve this question while the service is disabled.');
  availability = null;
  await page.click('#refresh-investigations');
  await page.waitForFunction(() => !document.querySelector('#investigation-send').disabled);
  page.off('request', availabilityRequest);
  await page.setRequestInterception(false);
  await page.$eval('#investigation-question', element => {element.value = '';});
  await page.setViewport({width: 1500, height: 1100});
  await page.waitForSelector('#specialists .specialist');
  assert.equal(await page.$eval('#investigations', element => element.hidden), false);
  assert.match(await page.$eval('#specialists', element => element.textContent), /hawk/i);
  assert.match(await page.$eval('#specialists', element => element.textContent), /spider/i);

  // A transport failure is injected only for this recovery check. The successful
  // journey below uses the real operator API, workers, gateway and fake inference.
  const question = 'Investigate the synthetic connectivity fixture. <img src=x onerror=window.__collaborationInjected=true>';
  let rejectOnce = true, denyPermissionOnce = true; const submissionKeys = [];
  await page.setRequestInterception(true);
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname === '/operator/conversations') {
      submissionKeys.push(JSON.parse(request.postData()).idempotencyKey);
      if (rejectOnce) {
        rejectOnce = false;
        request.respond({status: 502, contentType: 'application/json', body: JSON.stringify({error: 'Fixture transport interruption; retry.'})});
        return;
      }
      if (denyPermissionOnce) {
        denyPermissionOnce = false;
        request.respond({status: 409, contentType: 'application/json', body: JSON.stringify({code: 'communication-denied'})});
        return;
      }
    }
    request.continue();
  });
  await page.type('#investigation-question', question);
  await page.click('#investigation-send');
  await page.waitForSelector('#investigation-error:not([hidden])');
  assert.equal(await page.$eval('#investigation-question', element => element.value), question);
  await page.click('#investigation-send');
  await page.waitForFunction(() => document.querySelector('#collaboration-state').textContent.includes('permissions changed'));
  assert.equal(await page.$eval('#investigation-send', element => element.disabled), true);
  assert.equal(await page.$eval('#investigation-question', element => element.value), question);
  await page.click('#refresh-investigations');
  await page.waitForFunction(() => !document.querySelector('#investigation-send').disabled);
  await page.click('#investigation-send');
  await page.waitForFunction(() => document.querySelector('#investigation-status').textContent === 'Execution complete', {timeout: 90000});
  assert.equal(submissionKeys[0], submissionKeys[1], 'A retry preserves the idempotency key.');
  assert.equal(submissionKeys[1], submissionKeys[2], 'A permission recovery preserves the idempotency key.');
  assert.equal(await page.$eval('#investigation-question', element => element.value), '');
  const exchange = await page.$eval('#conversation-messages', element => element.textContent);
  assert.match(exchange, /Hawk requests Spider connectivity evidence/i);
  assert.match(exchange, /Investigation complete/i);
  assert(await page.$('#conversation-messages [data-sender="spider"][data-kind="result"]'), 'Spider publishes its result.');
  assert(await page.$('#conversation-messages [data-sender="gateway"] .conversation-evidence'), 'Gateway captures evidence from the delegated read.');
  assert.match(await page.$eval('.conversation-evidence', element => element.textContent), /synthetic/i);
  assert.equal(await page.$('#conversation-messages img'), null);
  assert.equal(await page.evaluate(() => Boolean(window.__collaborationInjected)), false);
  assert.match(exchange, /<img src=x/);
  assert.equal(await page.$eval('[data-investigation-progress]', element => element.open), false);
  assert(await page.$eval('#conversation-messages [data-kind=answer]', element => Boolean(element.compareDocumentPosition(document.querySelector('[data-investigation-progress]')) & Node.DOCUMENT_POSITION_FOLLOWING)), 'The response precedes execution detail.');
  const summary = await page.$eval('#conversation-messages [data-kind="answer"] .conversation-text', element => element.textContent);
  assert(summary.length <= 720 && summary.split(/\s+/).length < 100);
  await page.click('[data-investigation-progress] > summary');
  assert.equal(await page.$eval('[data-investigation-progress]', element => element.open), true);
  const selectedHash = await page.evaluate(() => location.hash);
  assert.match(selectedHash, /investigation=/);
  await page.reload({waitUntil: 'networkidle0'});
  await page.waitForFunction(() => document.querySelector('#investigation-status').textContent === 'Execution complete');
  assert.equal(await page.evaluate(() => location.hash), selectedHash);
  assert.equal(await page.$eval('#conversation-messages', element => element.textContent), exchange);
  assert.equal(await page.evaluate(() => Object.values(localStorage).some(value => value.includes('Investigate the synthetic'))), false);
  let historyCount = await page.$$eval('.conversation-item', elements => elements.length);
  for (const [width, height] of [[1500, 1100], [390, 844]]) {
    await page.setViewport({width, height, deviceScaleFactor: 1});
    for (const theme of ['dark', 'light']) {
      await page.evaluate(value => {document.documentElement.dataset.lhTheme = document.documentElement.dataset.theme = value;}, theme);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, `${width}px ${theme}: no horizontal page overflow`);
      await page.screenshot({path: `.state/collaboration-previews/${width}-${theme}.png`, fullPage: true});
    }
  }
  await page.focus('#tab-investigations'); await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'tab-definitions');
  await page.keyboard.press('Enter');
  assert.equal(await page.$eval('#definitions', element => element.hidden), false);
  await page.waitForSelector('#manifest-editor .cm-editor');
  assert(await page.$('#manifest-editor .cm-editor'), 'The definition editor is preserved.');
  await page.focus('#tab-manifest'); await page.keyboard.press('ArrowRight');
  assert.equal(await page.$eval('#tab-instructions', element => element.getAttribute('aria-selected')), 'true');
  await page.click('#tab-investigations');
  // Finish layout checks before deliberately holding the cancellation upstream.
  const textSize = await verifyTextSize(browser, page, process.env.HERD_AGENT_UI_URL);
  // A real standalone AgentHost query and a fresh browser share durable product history.
  const personalContext = await browser.createBrowserContext();
  const personal = await personalContext.newPage();
  await personal.goto(process.env.HERD_AGENT_UI_URL,{waitUntil:'networkidle0'});
  await personal.waitForFunction(()=>!document.querySelector('#send').disabled);
  const legacy=await personal.evaluate(async()=>{
    const before=await (await fetch('/api/tasks')).json();
    const response=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'FIXTURE_MACHINE_CONTRACT preserve legacy scheduled HTTP calls'})});
    const result=await response.json(),after=await (await fetch('/api/tasks')).json();
    return {contract:JSON.parse(result.answer).contract,before:before.length,after:after.length};
  });
  assert.equal(legacy.contract,'preserved');assert.equal(legacy.after,legacy.before,'Legacy scheduled HTTP calls do not enter shared query history.');
  let denyFirst=true,holdHistory=true;const pendingHistory=[];await personal.setRequestInterception(true);
  personal.on('request',request=>{if(denyFirst && request.url().endsWith('/api/chat')){denyFirst=false;}else if(holdHistory && request.url().endsWith('/api/tasks'))pendingHistory.push(request);else request.continue();});
  await personal.type('#message','FIXTURE_TASK_CARD render fictional readings with unknown data');
  const held=personal.waitForRequest(request=>request.url().endsWith('/api/chat'));
  const heldHistory=personal.waitForRequest(request=>request.url().endsWith('/api/tasks'));
  await personal.click('#send');const pendingRequest=await held;
  assert.equal(await personal.$eval('.task-card',e=>e.dataset.status),'submitting','An unacknowledged request is not labeled accepted.');
  await heldHistory;await new Promise(resolve=>setTimeout(resolve,6500));
  assert.equal(pendingHistory.length,1,'A stalled history read must not create overlapping polling requests.');
  holdHistory=false;for(const request of pendingHistory)await request.respond({status:200,contentType:'application/json',body:'[]'});
  await pendingRequest.respond({status:503,contentType:'application/json',body:JSON.stringify({error:'Synthetic history admission unavailable.',code:'history-admission-blocked'})});
  await personal.waitForSelector('.task-card[data-status="not-accepted"]');
  await personal.waitForFunction(()=>!document.querySelector('#send').disabled);
  assert.match(await personal.$eval('#message',e=>e.value),/FIXTURE_TASK_CARD/);
  await personal.click('#send');
  await personal.waitForSelector('.task-card[data-status="returned"]',{timeout:30000});
  await personal.waitForFunction(()=>!document.querySelector('#send').disabled);
  assert(await personal.$('.task-card table'));
  assert.equal(await personal.$('.task-card img'),null);
  assert.equal(await personal.evaluate(()=>Boolean(window.__taskInjected)),false);
  const replay=await personal.evaluate(async()=>{
    const records=await (await fetch('/api/tasks')).json(),latest=records[0];
    const before=await (await fetch('/api/telemetry')).json();
    const cached=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'FIXTURE_TASK_CARD render fictional readings with unknown data',requestId:latest.requestKey,retainPublicQuery:true})});
    const body=await cached.json();
    const conflict=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'Different question',requestId:latest.requestKey,retainPublicQuery:true})});
    const after=await (await fetch('/api/telemetry')).json();
    return {id:latest.id,cached:body.executionId,conflict:conflict.status,samplesBefore:before.samples.length,samplesAfter:after.samples.length};
  });
  assert.equal(replay.cached,replay.id);assert.equal(replay.conflict,409);assert.equal(replay.samplesAfter,replay.samplesBefore,'A retained request is not run again.');
  await personalContext.close();
  const freshContext=await browser.createBrowserContext(),fresh=await freshContext.newPage();
  await fresh.goto(process.env.HERD_AGENT_UI_URL,{waitUntil:'networkidle0'});
  await fresh.waitForSelector('.history-item');
  await fresh.click('.history-item');await fresh.waitForSelector('.task-card[data-status="returned"]');
  assert.match(await fresh.$eval('.task-card',e=>e.textContent),/Example room/);
  await fresh.setViewport({width:390,height:1000});
  for(const theme of ['light','dark']){
    await fresh.evaluate(theme=>document.documentElement.dataset.lhTheme = document.documentElement.dataset.theme = theme,theme);
    assert.equal(await fresh.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    await fresh.$eval('.task-card',element=>element.scrollIntoView({block:'start'}));
    await fresh.screenshot({path:`.state/collaboration-previews/individual-390-${theme}.png`});
  }
  await fresh.focus('details[data-section="activity"] > summary');await fresh.keyboard.press('Space');
  assert.equal(await fresh.$eval('details[data-section="activity"]',e=>e.open),true);
  await freshContext.close();
  await page.click('#refresh-investigations');
  await page.waitForSelector('.conversation-item[data-request-kind="individual"]');
  await page.click('.conversation-item[data-request-kind="individual"]');
  await page.waitForSelector('.task-card[data-status="returned"]');
  assert(await page.$('.task-card table'));
  assert.equal(await page.evaluate(()=>new URLSearchParams(location.hash.slice(1)).get('view')),'activity');
  assert.equal(await page.evaluate(()=>new URLSearchParams(location.hash.slice(1)).get('task')),
    await page.$eval('#conversation-messages',element=>element.dataset.taskId));
  await page.reload({waitUntil:'networkidle0'});await page.waitForSelector('.task-card[data-status="returned"]');
  await page.screenshot({path:'.state/collaboration-previews/shared-history.png',fullPage:true});
  await page.goto(url+selectedHash,{waitUntil:'networkidle0'});
  await page.waitForFunction(()=>document.querySelector('#investigation-status').textContent==='Execution complete');
  const partial=await page.$$('.conversation-item');
  for(const item of partial){if((await item.evaluate(e=>e.textContent)).includes('FIXTURE_INSUFFICIENT')){await item.click();break;}}
  await page.waitForSelector('.task-card[data-status="insufficient-evidence"]');
  assert.match(await page.$eval('.task-card',e=>e.textContent),/Available result/);
  await page.screenshot({path:'.state/collaboration-previews/partial-result.png',fullPage:true});
  for(const item of await page.$$('.conversation-item')){if((await item.evaluate(e=>e.textContent)).includes('FIXTURE_UNSUPPORTED_HOME')){await item.click();break;}}
  await page.waitForSelector('.task-card[data-status="failed"]');
  assert.equal(await page.$eval('.task-agent',e=>e.textContent),'Hawk','A specialist who did not participate is not shown as a completed handoff.');
  await page.goto(url+selectedHash,{waitUntil:'networkidle0'});await page.waitForFunction(()=>document.querySelector('#investigation-status').textContent==='Execution complete');
  historyCount++;
  await page.click('#new-investigation');
  await page.type('#investigation-question', 'SLOW_CANCEL synthetic fixture task');
  await page.click('#investigation-send');
  await page.waitForSelector('#investigation-cancel:not([hidden])');
  await page.click('#investigation-cancel');
  await page.waitForFunction(() => document.querySelector('#investigation-status').textContent === 'cancelled', {timeout: 20000});
  assert.equal(await page.$eval('#investigation-cancel', element => element.hidden), true);
  assert.equal(await page.$$eval('.conversation-item', elements => elements.length), historyCount + 1);
  await page.screenshot({path: '.state/collaboration-previews/cancelled-light.png', fullPage: true});
  assert.deepEqual(errors, []);
  console.log(JSON.stringify({realOperatorApi: true, fakeInference: true, hawkSpiderExchange: true, persistedServerHistory: true, standaloneFreshBrowserHistory:true, sharedHistory:true, safeResultTables:true, cancellation: true, retryDraftAndKey: true, literalUntrustedText: true, definitionsRetained: true, keyboard: true, viewports: [1500, 390], themes: ['dark', 'light'], textSize, scriptErrors: errors}));
} finally { await browser.close(); }
