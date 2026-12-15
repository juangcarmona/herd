import assert from 'node:assert/strict';

export async function verifyTextSize(browser, operator, agentUrl) {
  assert.equal(new URL(agentUrl).hostname, '127.0.0.1');
  const rootSize = page => page.$eval('html', element => parseFloat(getComputedStyle(element).fontSize));
  assert.equal(await rootSize(operator), 20, 'The default is larger than the browser baseline.');
  await operator.select('#text-size', '150');
  assert.equal(await rootSize(operator), 24);
  await operator.reload({waitUntil: 'networkidle0'});
  assert.equal(await rootSize(operator), 24, 'A reload retains the chosen size.');

  const agent = await browser.newPage();
  const errors = [];
  agent.on('pageerror', error => errors.push(error.message));
  try {
    await agent.goto(agentUrl, {waitUntil: 'networkidle0'});
    await agent.waitForSelector('.empty-conversation');
    assert.equal(await rootSize(agent), 24, 'The setting follows navigation to a different agent port.');
    await agent.select('#text-size', '100');
    const normal = await agent.$eval('#message', element => parseFloat(getComputedStyle(element).fontSize));
    await agent.select('#text-size', '200');
    assert.equal(await agent.$eval('#message', element => parseFloat(getComputedStyle(element).fontSize)), normal * 2);
    await operator.bringToFront();
    await operator.waitForFunction(() => document.documentElement.dataset.textSize === '200');
    assert.equal(await rootSize(operator), 32, 'An already-open console refreshes its shared preference on focus.');

    for (const [page, name] of [[operator, 'operator'], [agent, 'agent']]) {
      await page.bringToFront();
      for (const width of [320, 390, 768, 1500]) {
        await page.setViewport({width, height: 1000, deviceScaleFactor: 1});
        for (const theme of ['light', 'dark']) {
          await page.evaluate(value => {document.documentElement.dataset.lhTheme = document.documentElement.dataset.theme = value;}, theme);
          for (const size of ['100', '125', '150', '200']) {
            await page.select('#text-size', size);
            assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false,
              `${name} ${width}px ${theme} at ${size}% must reflow without page overflow.`);
            assert.equal(await page.$eval('#text-size', element => element.getBoundingClientRect().width > 0), true);
            if (name === 'agent') {
              await page.$eval('.agent-metrics',element=>element.open=true);
              assert.equal(await page.$$eval('.metric', elements => elements.every(element => element.scrollWidth <= element.clientWidth + 1)), true,
                `Metric content must fit its card at ${width}px and ${size}%.`);
              assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
              await page.$eval('.agent-metrics',element=>element.open=false);
            }
            if (width === 390 || width === 1500) {
              await page.screenshot({path: `.state/collaboration-previews/${name}-${width}-${theme}-${size}.png`});
            }
          }
          if (width === 390 && name === 'operator') {
            await page.click('#tab-definitions');
            await page.select('#text-size', '100');
            const normalEditor = await page.$eval('.cm-content', element => parseFloat(getComputedStyle(element).fontSize));
            await page.select('#text-size', '200');
            assert.equal(await page.$eval('.cm-content', element => parseFloat(getComputedStyle(element).fontSize)), normalEditor * 2);
            assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
            await page.$eval('.cm-content', element => element.scrollIntoView({block: 'center'}));
            await page.screenshot({path: `.state/collaboration-previews/editor-${theme}-200.png`});
            await page.click('#tab-investigations');
          }
          if (width <= 760 && name === 'agent') {
            await page.click('#menu-toggle');
            assert.equal(await page.$eval('.workspace-label', element => element.scrollWidth <= element.clientWidth + 1), true);
            assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
            if (width === 390) await page.screenshot({path: `.state/collaboration-previews/agent-menu-${theme}-200.png`});
            await page.click('#menu-toggle');
          }
        }
      }
    }
    await operator.select('#text-size', '150');
    await operator.focus('#text-size');
    await operator.keyboard.press('ArrowUp');
    await operator.keyboard.press('Enter');
    await operator.waitForFunction(() => document.documentElement.dataset.textSize === '125');
    assert.equal(await operator.$eval('#text-size', element => document.activeElement === element), true);
    assert.deepEqual(errors, []);
  } finally { await agent.close(); }

  const restricted = await browser.createBrowserContext();
  try {
    const page = await restricted.newPage();
    await page.evaluateOnNewDocument(() => {
      Object.defineProperty(Document.prototype, 'cookie', {
        get() {throw new DOMException('Storage blocked', 'SecurityError');},
        set() {throw new DOMException('Storage blocked', 'SecurityError');}
      });
      Object.defineProperty(window, 'localStorage', {get() {throw new DOMException('Storage blocked', 'SecurityError');}});
    });
    await page.goto(agentUrl, {waitUntil: 'networkidle0'});
    await page.select('#text-size', '200');
    await page.evaluate(() => window.dispatchEvent(new Event('focus')));
    assert.equal(await rootSize(page), 32, 'Blocked storage preserves the working in-page control.');
  } finally { await restricted.close(); }
  return {defaultPercent: 125, maximumPercent: 200, reload: true, sharedAcrossPorts: true, keyboard: true, blockedStorage: true};
}
