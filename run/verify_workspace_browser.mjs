import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import puppeteer from 'puppeteer';

assert.ok(['enabled','disabled'].includes(process.env.HERD_WORKSPACE_TEST),'Use the owned Python wrapper.');
const root = 'http://127.0.0.1:17640';
const out = '.state/workspace-previews';
await mkdir(out,{recursive:true});
const browser = await puppeteer.launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH || undefined,args:['--no-sandbox']});
const errors = [];
try {
  const page = await browser.newPage();
  page.on('pageerror',error => errors.push(error.message));
  page.on('dialog',dialog => dialog.accept());
  await page.setViewport({width:1440,height:1000});
  await page.goto(root+'/',{waitUntil:'networkidle0'});
  const nav = async view => {
    if (await page.$eval('#navigation',node => !node.getClientRects().length)) await page.click('#navigation-toggle');
    await page.click(`[data-nav="${view}"]`);
    await page.waitForFunction(view => document.querySelector(`[data-nav="${view}"]`).getAttribute('aria-current') === 'page',{},view);
  };
  const mode = process.env.HERD_WORKSPACE_TEST;
  if (mode === 'disabled') {
    await page.waitForFunction(() => document.getElementById('pack-state').textContent.includes('not enabled'));
    assert.equal(await page.$eval('#send',node=>node.disabled),true);
    await nav('agents'); await page.waitForSelector('.agent-card');
    await nav('activity'); await page.waitForFunction(()=>document.getElementById('history-state')?.textContent==='No saved requests yet.');
    await nav('settings'); assert.equal(await page.$eval('#connections-toggle',node=>node.getClientRects().length>0),true);
    assert.equal(new URL(page.url()).origin,root);
  } else {
    await page.waitForFunction(()=>!document.getElementById('send').disabled);
    await page.type('#message','Keep this new-conversation draft.');
    await nav('agents'); await page.waitForSelector('.agent-card');
    await page.click('.agent-card a[href*="agent=shepherd"]');
    await page.waitForSelector('#agent-detail:not([hidden])');
    const showMetrics = await page.$('#agent-detail > details:last-child > summary');
    await showMetrics.click();
    await page.waitForFunction(()=>document.getElementById('agent-detail').textContent.includes('Recorded runs'));
    assert.equal(new URL(page.url()).origin,root);
    await page.click('#agent-detail button');
    await page.waitForFunction(()=>!document.getElementById('conversation').hidden);
    assert.equal(await page.$eval('#recipient',node=>node.value),'shepherd');
    assert.equal(await page.$eval('#message',node=>node.value),'Keep this new-conversation draft.');
    await nav('settings'); await page.goBack();
    await page.waitForFunction(()=>document.querySelector('[data-nav="chat"]').getAttribute('aria-current')==='page');
    assert.equal(await page.$eval('#message',node=>node.value),'Keep this new-conversation draft.');
    await page.goForward(); await page.waitForFunction(()=>!document.getElementById('settings-view').hidden);
    await nav('agents'); await page.waitForSelector('.agent-card');
    await page.click('.agent-card a[href*="agent=shepherd"]');
    await page.waitForSelector('#agent-detail:not([hidden])');
    await page.click('#agent-detail a[href*="edit=1"]');
    await page.waitForFunction(()=>document.getElementById('lint-state')?.textContent==='✓ No errors');
    await page.click('#tab-instructions'); await page.click('#instructions-editor .cm-content');
    await page.keyboard.down('Control'); await page.keyboard.press('End'); await page.keyboard.up('Control');
    await page.keyboard.type('\nOwned unsaved editor draft.');
    await nav('activity'); await page.waitForSelector('.conversation-item');
    await page.click('.conversation-item');
    await page.waitForFunction(()=>document.getElementById('conversation-messages').textContent.includes('OWNED_RETAINED_RESULT'));
    assert.equal(await page.$('#conversation-messages img'),null);
    assert.equal(await page.evaluate(()=>Boolean(window.__injected)),false);
    await page.click('#tab-definitions');
    await page.waitForFunction(()=>!document.getElementById('definitions').hidden);
    assert.match(await page.$eval('#instructions-editor .cm-content',node=>node.textContent),/Owned unsaved editor draft/);
    // Saving only the owned temporary definition lets the bookmark/reload tests proceed without data loss.
    await page.waitForFunction(()=>!document.getElementById('save').disabled); await page.click('#save');
    await page.waitForFunction(()=>document.getElementById('notice').textContent.startsWith('Draft saved.'));
    // A delayed editor response cannot replace a more recently selected definition.
    await page.setRequestInterception(true);
    const definitionRequest = page.waitForRequest(request => request.url() === root+'/operator/agents/owl');
    const holdDefinition = request => {
      if (request.url() !== root+'/operator/agents/owl') request.continue();
    };
    page.on('request',holdDefinition);
    await page.evaluate(()=>location.hash='view=agents&agent=owl&edit=1');
    const delayedDefinition = await definitionRequest;
    await nav('settings');
    await delayedDefinition.continue();
    page.off('request',holdDefinition);
    await page.setRequestInterception(false);
    await page.waitForNetworkIdle();
    assert.equal(new URL(page.url()).hash,'#view=settings');
    await page.click('#new-thread');
    // Previous cards must not remain clickable while a new catalog is loading.
    await page.setRequestInterception(true);
    const catalogUrl = root+'/operator/catalog';
    const catalogRequest = page.waitForRequest(request => request.url() === catalogUrl);
    const holdCatalog = request => {if (request.url() !== catalogUrl) request.continue();};
    page.on('request',holdCatalog);
    await nav('agents');
    const delayedCatalog = await catalogRequest;
    assert.equal(await page.$$eval('.agent-card',nodes=>nodes.length),0);
    assert.equal(await page.$eval('#agents-state',node=>node.textContent),'Loading agents…');
    await delayedCatalog.continue();
    page.off('request',holdCatalog);
    await page.setRequestInterception(false);
    await page.waitForSelector('.agent-card');
    const currentCard = await page.$('.agent-card a[href*="agent=shepherd"]');
    // Hash navigation can emit both popstate and hashchange for the same URL.
    await page.evaluate(async () => {
      dispatchEvent(new PopStateEvent('popstate'));
      dispatchEvent(new HashChangeEvent('hashchange'));
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    });
    assert.equal(await currentCard.evaluate(node=>node.isConnected),true);
    await page.click('.agent-card a[href*="agent=shepherd"]');
    await page.waitForSelector('#agent-detail:not([hidden])');
    await page.click('#agent-detail a[href*="edit=1"]');
    await page.waitForFunction(()=>!document.getElementById('definitions').hidden);
    assert.equal(await page.$eval('#agent-name',node=>node.value),'shepherd');
    // History completion must keep the screen and address chosen while it was loading.
    await page.setRequestInterception(true);
    const historyUrl = root+'/operator/tasks/'+process.env.HERD_TEST_TASK;
    const historyRequest = page.waitForRequest(request => request.url() === historyUrl);
    const holdHistory = request => {if (request.url() !== historyUrl) request.continue();};
    page.on('request',holdHistory);
    await nav('activity');
    const delayedHistory = await historyRequest;
    await nav('settings');
    await delayedHistory.continue();
    page.off('request',holdHistory);
    await page.setRequestInterception(false);
    await page.waitForNetworkIdle();
    assert.equal(new URL(page.url()).hash,'#view=settings');
    assert.equal(await page.$eval('#settings-view',node=>node.hidden),false);
    await page.goto(root+'/#task='+process.env.HERD_TEST_TASK,{waitUntil:'networkidle0'});
    await page.waitForFunction(()=>document.getElementById('conversation-messages')?.textContent.includes('OWNED_RETAINED_RESULT'));
    assert.equal(new URL(page.url()).pathname,'/operator/pack');
    await page.reload({waitUntil:'networkidle0'});
    await page.waitForFunction(()=>document.getElementById('conversation-messages')?.textContent.includes('OWNED_RETAINED_RESULT'));
    await page.goto(root+'/operator/pack#view=chat&thread='+process.env.HERD_TEST_THREAD,{waitUntil:'networkidle0'});
    await page.waitForFunction(()=>!document.getElementById('send').disabled);
    assert.equal(await page.$eval('#busy-controls',node=>node.hidden),true);
    assert.equal(await page.$eval('#activity',node=>node.open),false);
    assert.equal(await page.$eval('#new-routine',node=>node.open),false);
    // Completing a request from another thread must not erase the new draft.
    await page.setRequestInterception(true);
    const pending = page.waitForRequest(request => request.method() === 'POST' && request.url().endsWith('/messages'));
    const intercept = request => {
      if (request.method() !== 'POST' || !request.url().endsWith('/messages')) request.continue();
    };
    page.on('request',intercept);
    await page.type('#message','Owned queued request; no worker is running.');
    await page.click('#send');
    const submission = await pending;
    await nav('settings');
    await page.click('#new-thread');
    await page.$eval('#message',node=>node.value='Draft written while a different request was pending.');
    await submission.continue();
    await page.waitForFunction(()=>!document.getElementById('send').disabled);
    assert.equal(await page.$eval('#message',node=>node.value),'Draft written while a different request was pending.');
    assert.equal(await page.$eval('#thread-title',node=>node.textContent),'New conversation');
    page.off('request',intercept);
    await page.setRequestInterception(false);
    for (const [width,height] of [[360,800],[414,896],[1440,1000]]) for (const theme of ['light','dark']) {
      await page.setViewport({width,height});
      await page.evaluate(theme=>document.documentElement.dataset.lhTheme=theme,theme);
      for (const size of ['100','125','200']) {
        await page.select('#text-size',size);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,`${width}/${theme}/${size}`);
      }
      await page.select('#text-size','125');
      await page.screenshot({path:`${out}/chat-${width}-${theme}.png`,fullPage:true});
      if(width<1000) {
        assert.equal(await page.$eval('#navigation',node=>node.getClientRects().length),0);
        await page.click('#navigation-toggle'); await page.keyboard.press('Escape');
        assert.equal(await page.$eval('#navigation-toggle',node=>node===document.activeElement),true);
      }
    }
    await page.setViewport({width:1440,height:1000}); await nav('agents'); await page.waitForSelector('.agent-card');
    await page.screenshot({path:out+'/agents.png',fullPage:true});
    await nav('settings'); await page.select('#appearance-mode','system');
    assert.equal(await page.$eval('html',node=>node.dataset.lhTheme),'system');
    await page.click('#theme');
    assert.equal(await page.$eval('#appearance-mode',node=>node.value),await page.$eval('html',node=>node.dataset.lhTheme));
  }
  assert.deepEqual(errors,[]);
  await writeFile(`${out}/${mode}-result.json`,JSON.stringify({result:'pass',mode,errors,realModelRequests:0}));
  console.log(`PASS unified Herd workspace (${mode}): same-origin navigation, retained records and applicable interaction checks.`);
} finally {await browser.close();}
