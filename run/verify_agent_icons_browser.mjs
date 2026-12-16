import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import puppeteer from 'puppeteer';

assert.ok(process.env.HERD_ICON_TEST_THREAD, 'Run the owned Python wrapper.');
const root = 'http://127.0.0.1:17640';
const out = '.state/animal-icon-previews';
await mkdir(out, {recursive:true});
const browser = await puppeteer.launch({headless:true,
  executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined, args:['--no-sandbox']});
const errors = [];
try {
  const page = await browser.newPage();
  page.on('pageerror', error => errors.push(error.message));
  await page.setViewport({width:1600,height:1050});
  await page.goto(root+'/operator/pack#view=agents', {waitUntil:'networkidle0'});
  await page.waitForSelector('.agent-card-heading img');
  await page.waitForFunction(() => [...document.querySelectorAll('.agent-card img')].length === 7 &&
    [...document.querySelectorAll('.agent-card img')].every(image => image.complete && image.naturalWidth > 0));
  const expected = ['cricket','dolphin','hawk','owl','shepherd','spider','suricata'];
  const portraits = await page.$$eval('.agent-card img', images => images.map(image =>
    image.getAttribute('src').split('/').at(-1).replace('.svg','')).sort());
  assert.deepEqual(portraits, expected);
  const sources = JSON.parse(await readFile('ui/animal-icons/sources.json', 'utf8'));
  for (const source of sources) {
    const response = await fetch(root+'/animal-icons/'+source.file);
    assert.equal(response.status, 200, source.file);
    assert.match(response.headers.get('content-type'), /image\/svg\+xml/);
    assert.equal(createHash('sha256').update(Buffer.from(await response.arrayBuffer())).digest('hex'), source.sha256);
  }
  // Unknown names, including object-property names, keep their literal initials.
  assert.deepEqual(await page.evaluate(async () => {
    const {agentAvatar} = await import('/agent-icons.js');
    return ['new-specialist','constructor'].map(name => {
      const avatar = agentAvatar(name);
      return {text:avatar.textContent, image:Boolean(avatar.querySelector('img')), hidden:avatar.getAttribute('aria-hidden')};
    });
  }), [{text:'NE',image:false,hidden:'true'},{text:'CO',image:false,hidden:'true'}]);
  for (const theme of ['light','dark']) {
    await page.evaluate(theme => document.documentElement.dataset.lhTheme = theme, theme);
    await page.screenshot({path:`${out}/desktop-agents-${theme}.png`,fullPage:true});
  }
  await page.click('.agent-card a[href*="agent=shepherd"]');
  await page.waitForSelector('#agent-detail:not([hidden]) img');
  await page.click('#agent-detail button');
  await page.waitForFunction(() => document.getElementById('recipient').value === 'shepherd');
  assert.match(await page.$eval('#recipient-portrait img', image => image.src), /shepherd\.svg$/);
  await page.goto(root+'/operator/pack#view=chat&thread='+process.env.HERD_ICON_TEST_THREAD, {waitUntil:'networkidle0'});
  await page.waitForSelector('.message[data-kind=answer] .animal-avatar img');
  assert.match(await page.$eval('.message[data-kind=answer] .animal-avatar img', image => image.src), /owl\.svg$/);
  await page.select('#recipient', 'shepherd');
  for (const theme of ['light','dark']) {
    await page.evaluate(theme => document.documentElement.dataset.lhTheme = theme, theme);
    await page.evaluate(() => document.activeElement?.blur());
    await page.screenshot({path:`${out}/desktop-conversation-${theme}.png`,fullPage:true});
  }
  for (const [width,height] of [[1440,1000],[1920,1080],[390,844]]) {
    await page.setViewport({width,height});
    for (const size of ['100','125','200']) {
      await page.select('#text-size',size);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),false,`${width}/${size}`);
    }
  }
  // A failed image request must keep the speaker's usable initials.
  await page.setRequestInterception(true);
  page.on('request', request => request.url().endsWith('/animal-icons/fox.svg') ? request.abort() : request.continue());
  await page.evaluate(async () => {
    const {agentAvatar} = await import('/agent-icons.js');
    const avatar = agentAvatar('fox'); avatar.id='failed-image-check'; document.body.append(avatar);
  });
  await page.waitForFunction(() => document.getElementById('failed-image-check').textContent === 'FO');
  await page.$eval('#failed-image-check', element => element.remove());
  assert.deepEqual(errors, []);
  await writeFile(out+'/result.json',JSON.stringify({result:'pass',source:'owned local fixture',
    illustratedAgents:expected,packagedSvgCount:sources.length,unknownNameFallback:true,failedImageFallback:true,
    viewportWidths:[1440,1600,1920,390],textSizes:[100,125,200],realModelRequests:0,errors},null,2));
  console.log('PASS real workspace: seven agent portraits, 97 packaged SVG hashes, speaker/recipient identity, fallbacks and desktop/mobile text scaling.');
} finally { await browser.close(); }
