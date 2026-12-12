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
  await page.goto(url, {waitUntil: 'networkidle0'});
  await page.waitForSelector('#specialists .specialist');
  assert.equal(await page.$eval('#investigations', element => element.hidden), false);
  assert.match(await page.$eval('#specialists', element => element.textContent), /hawk/i);
  assert.match(await page.$eval('#specialists', element => element.textContent), /spider/i);

  // A transport failure is injected only for this recovery check. The successful
  // journey below uses the real operator API, workers, gateway and fake inference.
  const question = 'Investigate the synthetic connectivity fixture. <img src=x onerror=window.__collaborationInjected=true>';
  let rejectOnce = true; const submissionKeys = [];
  await page.setRequestInterception(true);
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname === '/operator/conversations') {
      submissionKeys.push(JSON.parse(request.postData()).idempotencyKey);
      if (rejectOnce) {
        rejectOnce = false;
        request.respond({status: 502, contentType: 'application/json', body: JSON.stringify({error: 'Fixture transport interruption; retry.'})});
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
  await page.waitForFunction(() => document.querySelector('#investigation-status').textContent === 'completed', {timeout: 90000});
  assert.equal(submissionKeys[0], submissionKeys[1], 'A retry preserves the idempotency key.');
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
  const selectedHash = await page.evaluate(() => location.hash);
  assert.match(selectedHash, /investigation=/);
  await page.reload({waitUntil: 'networkidle0'});
  await page.waitForFunction(() => document.querySelector('#investigation-status').textContent === 'completed');
  assert.equal(await page.evaluate(() => location.hash), selectedHash);
  assert.equal(await page.$eval('#conversation-messages', element => element.textContent), exchange);
  assert.equal(await page.evaluate(() => Object.values(localStorage).some(value => value.includes('Investigate the synthetic'))), false);
  const historyCount = await page.$$eval('.conversation-item', elements => elements.length);
  for (const [width, height] of [[1500, 1100], [390, 844]]) {
    await page.setViewport({width, height, deviceScaleFactor: 1});
    for (const theme of ['dark', 'light']) {
      await page.evaluate(value => {document.documentElement.dataset.theme = value;}, theme);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, `${width}px ${theme}: no horizontal page overflow`);
      await page.screenshot({path: `.state/collaboration-previews/${width}-${theme}.png`, fullPage: true});
    }
  }
  await page.focus('#tab-investigations'); await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'tab-definitions');
  await page.keyboard.press('Enter');
  assert.equal(await page.$eval('#definitions', element => element.hidden), false);
  assert(await page.$('#manifest-editor .cm-editor'), 'The definition editor is preserved.');
  await page.focus('#tab-manifest'); await page.keyboard.press('ArrowRight');
  assert.equal(await page.$eval('#tab-instructions', element => element.getAttribute('aria-selected')), 'true');
  await page.click('#tab-investigations');
  // Finish layout checks before deliberately holding the cancellation upstream.
  const textSize = await verifyTextSize(browser, page, process.env.HERD_AGENT_UI_URL);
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
  console.log(JSON.stringify({realOperatorApi: true, fakeInference: true, hawkSpiderExchange: true, persistedServerHistory: true, cancellation: true, retryDraftAndKey: true, literalUntrustedText: true, definitionsRetained: true, keyboard: true, viewports: [1500, 390], themes: ['dark', 'light'], textSize, scriptErrors: errors}));
} finally { await browser.close(); }
