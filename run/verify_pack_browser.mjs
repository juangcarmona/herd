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
  const fill = async (selector, value) => page.$eval(selector, (input, value) => {input.value = value; input.dispatchEvent(new Event('input',{bubbles:true}));}, value);
  const text = async value => page.waitForFunction(value => document.body.textContent.includes(value), {}, value);
  const button = async value => {
    await page.waitForFunction(value => [...document.querySelectorAll('button,a')].some(b=>b.textContent===value && !b.disabled && b.getClientRects().length), {}, value);
    await page.evaluate(value => [...document.querySelectorAll('button,a')].find(b=>b.textContent===value && !b.disabled && b.getClientRects().length).click(), value);
  };
  const send = async value => {await fill('#message',value); await page.click('#send');};
  await page.goto(root+'/');
  assert.equal(new URL(page.url()).pathname,'/operator/pack');
  await page.waitForFunction(()=>!document.getElementById('send').disabled);
  await send('CHOICE_CASE'); await button('Window');
  await text('Chosen Window in the owned fixture; no real household reading.');
  await page.reload(); await page.waitForFunction(()=>!document.getElementById('send').disabled);
  await send('FOLLOWUP_CASE'); await text('Follow-up retained Window.');
  const thread = await page.evaluate(()=>localStorage.getItem('herd.pack.thread'));
  await page.click('#connections-toggle'); await button('Authorize in Home Assistant');
  await button('Approve owned fixture');
  await page.waitForFunction(()=>location.pathname==='/operator/pack');
  assert.equal(thread, await page.evaluate(()=>localStorage.getItem('herd.pack.thread')));
  await page.click('#connections-toggle'); await button('Verify one permitted read');
  await text('Last check: verified · one-permitted-state-verified');
  await page.screenshot({path:out+'/mobile-authorized.png',fullPage:true});
  await button('Revoke this connection');
  await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>b.textContent==='Authorize in Home Assistant'));
  await page.keyboard.press('Escape');
  assert.equal(await page.$eval('#connections-toggle',el=>el===document.activeElement),true);
  await page.click('#routines summary');
  await fill('#routine-name','Owned read routine'); await fill('#routine-prompt','Check only the owned fixture sensor');
  await page.select('#routine-agent','shepherd'); await fill('#routine-time','23:59');
  await page.click('#routine-confirm'); await page.click('#create-routine'); await text('Owned read routine');
  await button('Pause future runs'); await button('Resume'); await button('Delete');
  await page.waitForFunction(()=>!document.querySelector('#routine-list h3'));
  for (const width of [393,1440]) for (const theme of ['light','dark']) for (const size of ['100','125','200']) {
    await page.setViewport({width,height:900,deviceScaleFactor:1});
    await page.evaluate(theme=>document.documentElement.dataset.lhTheme=theme,theme);
    await page.select('#text-size',size);
    const layout = await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));
    assert.ok(layout.scroll<=layout.width,JSON.stringify({width,theme,size,layout}));
    await page.screenshot({path:`${out}/${width}-${theme}-${size}.png`,fullPage:true});
  }
  assert.deepEqual(errors,[]);
  for (const kind of ['task','investigation']) {
    const fragment = '#' + kind + '=00000000000000000000000000000001';
    await page.goto(root+'/' + fragment);
    await page.waitForFunction(fragment=>location.pathname==='/operator/requests' && location.hash===fragment,{},fragment);
    await page.waitForSelector('#investigations');
  }
  await writeFile(out+'/result.json',JSON.stringify({result:'pass',source:'owned fixture only',journeys:[
    'Owl clarification and restart-safe follow-up','HA browser authorization, explicit read and provider revoke',
    'confirmed routine pause, resume and delete','12 mobile/desktop theme/text combinations','Escape focus return'],errors},null,2));
  console.log('PASS actual Chromium pack conversation, browser HA read/revoke, routine controls and12 viewport/theme/text combinations.');
} finally {await browser.close();}
