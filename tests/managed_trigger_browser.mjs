import assert from 'node:assert/strict';
import puppeteer from 'puppeteer';

const [url, thread, screenshot] = process.argv.slice(2);
assert.equal(url, 'http://127.0.0.1:17640');
const browser = await puppeteer.launch({
  headless: true, executablePath: process.env.PUPPETEER_EXECUTABLE_PATH || undefined,
  args: ['--no-sandbox']
});
try {
  const page = await browser.newPage();
  await page.setViewport({width: 1080, height: 900});
  await page.evaluateOnNewDocument(id => localStorage.setItem('herd.pack.thread', id), thread);
  await page.goto(url + '/operator/pack');
  await page.click('#routines > summary');
  await page.waitForFunction(() => document.getElementById('routine-list')?.innerText.includes('Last work: No news'));
  await page.click('#new-routine > summary');
  await page.select('#routine-agent', 'cricket');
  await page.type('#routine-name', 'Preview fixture');
  await page.type('#routine-prompt', 'Review the synthetic conference snapshot.');
  await page.click('#routine-on-change');
  await page.click('#preview-routine');
  await page.waitForFunction(() => document.getElementById('routine-preview')?.innerText.includes('Saved paused'));
  const cards = await page.$$('#routine-list .routine');
  assert.equal(cards.length, 1, 'Preview created a second routine');
  await page.click('#new-routine > summary');
  await page.click('#routine-list summary');
  await page.waitForFunction(() => document.querySelector('#routine-list details[open]')?.innerText.includes('cricket-source-change-v1'));
  const card = await page.$('#routine-list .routine');
  assert.match(await card.evaluate(node => node.innerText), /Delivery: No message/);
  await card.screenshot({path:screenshot});
} finally {
  await browser.close();
}
