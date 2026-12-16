import assert from 'node:assert/strict';
import {mkdir, writeFile} from 'node:fs/promises';
import puppeteer from 'puppeteer';

const root = 'http://127.0.0.1:17640';
const out = '.state/pack-previews';
await mkdir(out, {recursive:true});
// The only application and provider in this owned qualifier are loopback fixtures.
const browser = await puppeteer.launch({headless:true, executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined, args:['--no-sandbox']});
const errors = [];
try {
  const page = await browser.newPage();
  await page.setViewport({width:393, height:851, deviceScaleFactor:1});
  await page.evaluateOnNewDocument(() => {crypto.randomUUID = undefined;});
  page.on('pageerror', error => errors.push(error.message));
  await page.setRequestInterception(true);
  let catalogLimited = false;
  page.on('request', request => {
    if (request.url() === root+'/operator/catalog' && !catalogLimited) {
      catalogLimited = true;
      request.respond({status:429,contentType:'application/json',headers:{'Retry-After':'1'},body:JSON.stringify({code:'operator-rate-limited',message:'Owned rate limit: retry shortly.'})});
    } else request.continue();
  });
  const fill = async (selector, value) => page.$eval(selector, (input, value) => {input.value = value; input.dispatchEvent(new Event('input',{bubbles:true}));}, value);
  const text = async value => page.waitForFunction(value => document.body.textContent.includes(value), {}, value);
  const button = async value => {
    await page.waitForFunction(value => [...document.querySelectorAll('button,a')].some(b=>b.textContent===value && !b.disabled && b.getClientRects().length), {}, value);
    await page.evaluate(value => [...document.querySelectorAll('button,a')].find(b=>b.textContent===value && !b.disabled && b.getClientRects().length).click(), value);
  };
  const send = async value => {await fill('#message',value); await page.click('#send');};
  await page.goto(root+'/');
  assert.equal(new URL(page.url()).pathname,'/operator/pack');
  await text('Owned rate limit: retry shortly.');
  await page.waitForFunction(()=>[...document.getElementById('recipient').options].some(option=>option.value==='shepherd'));
  await send('CHOICE_CASE'); await button('Window');
  await text('Chosen Window in the owned fixture; no real household reading.');
  await page.reload({waitUntil:'networkidle0'}); await page.waitForFunction(()=>!document.getElementById('send').disabled);
  await send('FOLLOWUP_CASE'); await text('Follow-up retained Window.');
  const thread = await page.evaluate(()=>localStorage.getItem('herd.pack.thread'));
  await page.goto(root+'/operator/pack#view=settings');
  await page.click('#connections-toggle'); await button('Authorize in Home Assistant');
  await button('Approve owned fixture');
  await page.waitForFunction(()=>location.pathname==='/operator/pack' && document.querySelector('[data-nav="chat"][aria-current="page"]') && !document.getElementById('send').disabled);
  assert.equal(thread, await page.evaluate(()=>localStorage.getItem('herd.pack.thread')));
  await text('Follow-up retained Window.');
  await page.goto(root+'/operator/pack#view=settings');
  await page.click('#connections-toggle'); await button('Verify one permitted read');
  await text('Last check: verified · one-permitted-state-verified');
  await page.screenshot({path:out+'/mobile-authorized.png',fullPage:true});
  await button('Revoke this connection');
  await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>b.textContent==='Authorize in Home Assistant'));
  await page.keyboard.press('Escape');
  assert.equal(await page.$eval('#connections-toggle',el=>el===document.activeElement),true);
  await page.goto(root+'/operator/pack#view=chat&thread='+thread);
  await page.click('#routines > summary');
  await page.click('#new-routine > summary');
  await fill('#routine-name','Owned read routine'); await fill('#routine-prompt','Check only the owned fixture sensor');
  await page.select('#routine-agent','shepherd'); await fill('#routine-time','23:59');
  await page.click('#routine-confirm'); await page.click('#create-routine'); await text('Owned read routine');
  await button('Pause future runs'); await button('Resume'); await button('Delete');
  await page.waitForFunction(()=>!document.querySelector('#routine-list h3'));
  // A real three-column answer must remain readable without widening the phone page.
  await page.evaluate(async () => {
    const {markdown} = await import('/operator/pack/markdown.js');
    const article = document.createElement('article'); article.className = 'message'; article.id = 'table-fixture';
    article.append(markdown('| Category | Status | Detail |\n| --- | --- | --- |\n| Home sensors | Available | Sensor readings include units and source timestamps. |\n| Agenda | Not configured | No agenda access has been established. |\n| Entity | Available | `sensor.owned_long_identifier_for_narrow_viewports_temperature` |'));
    document.getElementById('transcript').append(article);
  });
  for (const width of [320,393,1440]) for (const theme of ['light','dark']) for (const size of ['100','125','200']) {
    await page.setViewport({width,height:900,deviceScaleFactor:1});
    await page.evaluate(theme=>document.documentElement.dataset.lhTheme=theme,theme);
    await page.select('#text-size',size);
    const layout = await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));
    assert.ok(layout.scroll<=layout.width,JSON.stringify({width,theme,size,layout}));
    const table = await page.$('#table-fixture .table-scroll');
    const geometry = await table.evaluate(node => ({width:node.clientWidth, scroll:node.scrollWidth,
      headerLines:[...node.querySelectorAll('th')].map(cell=>{const range=document.createRange();range.selectNodeContents(cell);return range.getClientRects().length;})}));
    assert.ok(geometry.headerLines.every(lines=>lines===1), 'Single-word headers still break across lines: '+JSON.stringify(geometry));
    if (width <= 393) {
      assert.ok(geometry.scroll > geometry.width, 'The answer columns still collapse to the phone width');
      await table.evaluate(node=>node.scrollIntoView({block:'center',inline:'nearest'}));
      await table.focus();
      assert.equal(await table.evaluate(node=>document.activeElement===node && node.getAttribute('role')==='region' && Boolean(node.getAttribute('aria-label'))), true);
      await table.evaluate(node=>node.scrollLeft=0);
      await page.keyboard.press('ArrowRight');
      await page.waitForFunction(()=>document.querySelector('#table-fixture .table-scroll').scrollLeft>0,{timeout:5000}).catch(async error=>{await page.screenshot({path:out+'/table-scroll-failure.png'});throw error;});
    }
    await page.screenshot({path:`${out}/${width}-${theme}-${size}.png`,fullPage:true});
  }
  // Idle and background tabs must leave capacity for other operator devices.
  assert.equal(await page.$eval('#transcript', node=>node.textContent.includes('Working on the conversation.')), false);
  assert.equal(await page.$eval('#activity-list', node=>node.textContent.includes('Working on the conversation.')), true);
  if (await page.$eval('#navigation',node=>!node.getClientRects().length)) await page.click('#navigation-toggle');
  await page.click('#new-thread');
  let polls = 0;
  page.on('request', request => {if (request.url().startsWith(root+'/operator/pack/status')) polls++;});
  await new Promise(resolve => setTimeout(resolve, 3200));
  assert.ok(polls <= 1, 'An idle tab is still polling every 1.5 seconds');
  const foreground = await browser.newPage();
  await foreground.bringToFront();
  await page.waitForFunction(()=>document.hidden);
  await new Promise(resolve => setTimeout(resolve, 200));
  const backgroundPolls = polls;
  await new Promise(resolve => setTimeout(resolve, 3200));
  assert.equal(polls, backgroundPolls, 'A hidden tab is still polling');
  const resumed = page.waitForResponse(response => response.url() === root+'/operator/pack/status');
  await page.bringToFront();
  assert.equal((await resumed).status(), 200);
  await foreground.close();
  // The same appearance and text preference must survive switching workspaces.
  await page.click('#theme');
  const palette = () => ({theme:document.documentElement.dataset.lhTheme,
    background:getComputedStyle(document.body).backgroundColor,
    font:getComputedStyle(document.body).fontFamily});
  const packPalette = await page.evaluate(palette);
  await page.goto(root+'/operator/requests?agent=shepherd');
  await page.waitForSelector('.cm-editor');
  assert.deepEqual(await page.evaluate(palette), packPalette);
  assert.equal(await page.$eval('#text-size', control=>control.value), '200');
  await page.click('#theme');
  const editorPalette = await page.evaluate(palette);
  await page.goto(root+'/operator/pack');
  await page.waitForFunction(()=>!document.getElementById('send').disabled);
  assert.deepEqual(await page.evaluate(palette), editorPalette);
  await page.screenshot({path:out+'/shared-appearance.png',fullPage:true});
  assert.deepEqual(errors,[]);
  for (const kind of ['task','investigation']) {
    const fragment = '#' + kind + '=00000000000000000000000000000001';
    await page.goto(root+'/' + fragment);
    await page.waitForFunction(fragment=>location.pathname==='/operator/pack' && new URLSearchParams(location.hash.slice(1)).get('view')==='activity' && [...new URLSearchParams(fragment.slice(1))].every(([key,value])=>new URLSearchParams(location.hash.slice(1)).get(key)===value),{},fragment);
    await page.waitForSelector('#investigations');
  }
  await writeFile(out+'/result.json',JSON.stringify({result:'pass',source:'owned fixture only',journeys:[
    'Owl clarification and restart-safe follow-up','HA browser authorization, explicit read and provider revoke',
    'confirmed routine pause, resume and delete','18 mobile/desktop theme/text combinations and keyboard-scrollable response tables','Escape focus return',
    'catalog recovery after a rate limit','idle polling reduction, hidden-tab pause and foreground refresh',
    'shared appearance and text preference across pack and agent definitions'],errors},null,2));
  console.log('PASS actual Chromium pack conversation, browser HA read/revoke, routine controls, 18 viewport/theme/text combinations, readable response tables and background polling.');
} finally {await browser.close();}
