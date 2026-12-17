import assert from 'node:assert/strict';
import {readFile, mkdir} from 'node:fs/promises';
import puppeteer from 'puppeteer';

const out = '.state/maintenance-previews';
await mkdir(out, {recursive:true});
const browser = await puppeteer.launch({headless:true, executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined, args:['--no-sandbox']});
try {
  const page = await browser.newPage();
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  const css = await readFile('node_modules/@juangcarmona/lighthouse-ui/tokens.css', 'utf8') +
    await readFile('src/Herd.ControlPlane/wwwroot/pack.css', 'utf8');
  const script = (await readFile('src/Herd.ControlPlane/wwwroot/pack-maintenance.js', 'utf8')).replace('export function ', 'function ');
  await page.setContent('<!doctype html><html lang="en"><head><style>' + css + '</style></head><body><main style="padding:1rem"><h1>Owned maintenance confirmation fixture</h1><section id="maintenance"></section></main></body></html>');
  await page.addScriptTag({content:script});
  await page.evaluate(() => {
    window.calls = [];
    window.detail = {thread:{id:'owned-thread'}, turns:[], maintenance:[{id:'owned-proposal', status:'pending', expiresAt:new Date(Date.now()+600000).toISOString()}]};
    window.render = () => renderMaintenance(document.getElementById('maintenance'), window.detail, async task => task(), async (path, body) => window.calls.push({path,body}));
    window.render();
  });
  assert.equal(await page.evaluate(() => calls.length), 0, 'Rendering performed an operation');
  for (const [width, theme, scale] of [[393,'light','125%'],[393,'dark','200%'],[1440,'light','125%'],[1440,'dark','200%']]) {
    await page.setViewport({width,height:900});
    await page.evaluate((theme,scale) => {document.documentElement.dataset.lhTheme=theme; document.documentElement.style.fontSize=scale;}, theme,scale);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Confirmation overflows viewport');
    await page.screenshot({path:out + '/' + width + '-' + theme + '.png',fullPage:true});
  }
  await page.evaluate(() => {detail.turns=[{status:'running'}]; render();});
  assert.equal(await page.$eval('#maintenance button', button => button.disabled), true, 'Active work enabled confirmation');
  await page.evaluate(() => {detail.turns=[]; render();});
  await page.focus('#maintenance button'); await page.keyboard.press('Enter');
  await page.waitForFunction(() => calls.length === 1);
  assert.deepEqual(await page.evaluate(() => calls[0]), {path:'/threads/owned-thread/maintenance/owned-proposal',body:{confirmed:true}});
  await page.evaluate(() => {detail.maintenance[0].status='confirmed'; render();});
  assert.equal((await page.$$('#maintenance button')).length, 0, 'Confirmed request still offers execution');
  await page.evaluate(() => {detail.maintenance[0].status='pending'; render();});
  await page.click('#maintenance button:last-child');
  await page.waitForFunction(() => calls.length === 2);
  assert.equal(await page.evaluate(() => calls[1].body.confirmed), false);
  await page.evaluate(() => {detail.maintenance[0].status='expired'; render();});
  assert.equal((await page.$$('#maintenance button')).length, 0, 'Expired proposal offers execution');
  assert.deepEqual(errors, []);
  console.log('PASS: maintenance card rendering, keyboard confirmation, exact payload, cancellation, busy/expired/confirmed states; mobile/desktop light/dark at 125/200%. No live source or effect.');
} finally { await browser.close(); }
