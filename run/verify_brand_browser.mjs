import assert from 'node:assert/strict';
import {mkdir, writeFile} from 'node:fs/promises';
import puppeteer from 'puppeteer';

assert.equal(process.env.HERD_BRAND_FIXTURE, '1', 'Run the owned Python wrapper.');
const root = 'http://127.0.0.1:17640';
const out = '.state/brand-previews';
await mkdir(out, {recursive:true});
const browser = await puppeteer.launch({headless:true,
  executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined, args:['--no-sandbox']});
const errors = [], results = [];
try {
  const page = await browser.newPage();
  page.on('pageerror', error => errors.push(error.message));
  await page.setViewport({width:1440,height:1000});
  for (const route of ['/', '/operator/pack', '/operator/requests']) {
    await page.goto(root + route, {waitUntil:'networkidle0'});
    await page.waitForFunction(() => document.querySelector('.herd-brand img')?.naturalWidth === 64);
    assert.equal(await page.title(), route === '/operator/requests' ? 'Herd · Activity' : 'Herd · Conversations');
    assert.equal(await page.$eval('.herd-brand', a => a.textContent.trim()), 'Herd');
    assert.equal(await page.$eval('.herd-brand img', image => image.alt), '');
    assert.ok(await page.$('aria/Herd[role="link"]'));
    assert.match(await page.$eval('.welcome-mark img', image => image.src), /owl\.svg$/);
    assert.equal(await page.$$eval('link[rel="icon"],link[rel="apple-touch-icon"]', icons => icons.length), 3);
  }
  for (const width of [1440,390]) {
    await page.setViewport({width,height:1000});
    for (const [theme, system] of [['light','dark'],['dark','light'],['system','dark'],['system','light']]) {
      await page.emulateMediaFeatures([{name:'prefers-color-scheme', value:system}]);
      await page.select('#appearance-mode', theme);
      for (const size of ['100','200']) {
        await page.select('#text-size', size);
        if (width === 390 && !await page.$eval('#navigation', e => e.getClientRects().length > 0))
          await page.click('#navigation-toggle');
        const view = await page.$eval('.herd-brand', link => ({
          name:link.textContent.trim(), image:link.querySelector('img').naturalWidth,
          tile:getComputedStyle(link.querySelector('.herd-brand__tile')).backgroundColor,
          width:link.querySelector('img').getBoundingClientRect().width,
          right:link.getBoundingClientRect().right,
        }));
        assert.equal(view.name, 'Herd');
        assert.equal(view.image, 64);
        assert.equal(view.width, 32);
        assert.equal(view.tile, 'rgb(255, 250, 240)');
        assert.ok(view.right <= width);
        if (width === 390) {
          const closeLeft = await page.$eval('#navigation-close', e => e.getBoundingClientRect().left);
          assert.ok(view.right + 8 <= closeLeft, 'The brand and mobile close control need separate focus space');
        }
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
        await page.focus('.herd-brand');
        await page.keyboard.press('Tab');
        await page.keyboard.down('Shift');
        await page.keyboard.press('Tab');
        await page.keyboard.up('Shift');
        assert.equal(await page.$eval('.herd-brand', e => e.matches(':focus-visible')), true);
        await page.screenshot({path:`${out}/${width}-${theme}-${system}-${size}.png`,fullPage:true});
        await page.keyboard.press('Enter');
        assert.equal(new URL(page.url()).hash, '#view=chat');
        if (width === 390) {
          await page.click('#navigation-toggle');
          const button = await page.$eval('#navigation-close', e => e.getBoundingClientRect().toJSON());
          assert.ok(button.right <= width && button.width >= 24);
          await page.click('#navigation-close');
          assert.equal(await page.$eval('#navigation-toggle', e => document.activeElement === e), true);
        }
        results.push({width,theme,system,textSize:Number(size)});
      }
    }
  }
  assert.deepEqual(errors, []);
  await writeFile(out + '/result.json', JSON.stringify({result:'pass',scenarios:results,
    accessibleModuleName:'Herd',portraitsPreserved:true,realModelRequests:0,errors},null,2));
  console.log(`PASS Herd branding: ${results.length} theme/viewport/text-size scenarios, keyboard navigation and original Owl portrait.`);
} finally { await browser.close(); }
