import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import puppeteer from 'puppeteer';

assert.equal(process.env.HERD_LIVE_FIXTURE,'1','Run the owned wrapper.');
const root='http://127.0.0.1:17640', out='.state/live-previews';
await mkdir(out,{recursive:true});
const browser=await puppeteer.launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH||undefined,args:['--no-sandbox']});
const errors=[],results=[];
try {
    const page=await browser.newPage();page.on('pageerror',e=>errors.push(e.message));
    await page.setViewport({width:1440,height:1100});
    await page.goto(root,{waitUntil:'networkidle0'});
    await page.waitForFunction(()=>!document.querySelector('#send').disabled);
    await page.type('#message','LIVE_STREAM_CASE');await page.click('#send');
    await page.waitForFunction(()=>document.querySelector('.cycle-text')?.textContent.includes('Public streamed prefix'),{timeout:15000});
    assert.equal(await page.$$('.message[data-kind="answer"]').then(n=>n.length),0,'Final answer appeared before provider completion');
    assert.equal(await page.$eval('.model-cycle',n=>n.dataset.state),'streaming');
    await page.$eval('.model-cycle summary',n=>n.focus());
    await page.keyboard.press('Enter');await page.keyboard.press('Enter');
    assert.equal(await page.$eval('.model-cycle details',n=>n.open),true);
    await page.screenshot({path:out+'/early-text.png',fullPage:true});
    await fetch(process.env.HERD_LIVE_MODEL+'/release',{method:'POST'});
    await page.waitForFunction(()=>[...document.querySelectorAll('#questions button')].some(n=>n.textContent==='Window'),{timeout:20000});
    assert.equal(await page.$eval('.model-cycle details',n=>n.open),true,'Completion discarded the explicitly expanded cycle');
    await page.$$eval('#questions button',nodes=>nodes.find(n=>n.textContent==='Window').click());
    await page.waitForFunction(()=>[...document.querySelectorAll('.message[data-kind="answer"]')].some(n=>n.textContent.includes('LIVE_DONE')),{timeout:20000});
    assert.equal(await page.$$('.model-cycle').then(n=>n.length),2,'Expected two authenticated model cycles');
    assert.equal(await page.$eval('body',n=>n.textContent.includes('PRIVATE_REASONING')),false);
    for (const width of [1440,390]) for (const theme of ['light','dark']) for (const size of ['100','200']) {
        await page.setViewport({width,height:1100});
        await page.select('#appearance-mode',theme);await page.select('#text-size',size);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,`${width}/${theme}/${size} overflow`);
        await page.$eval('.model-cycle summary',n=>n.focus());
        await page.keyboard.press('Enter');
        assert.equal(await page.$eval('.model-cycle summary',n=>document.activeElement===n),true);
        await page.screenshot({path:`${out}/${width}-${theme}-${size}.png`,fullPage:true});
        results.push({width,theme,textSize:Number(size)});
    }
    await page.reload({waitUntil:'networkidle0'});
    await page.waitForFunction(()=>document.querySelectorAll('.model-cycle').length===2);
    assert.equal(await page.$eval('body',n=>n.textContent.includes('PRIVATE_REASONING')),false);
    await page.setViewport({width:1440,height:1100});
    await page.select('#appearance-mode','light');await page.select('#text-size','100');
    await fetch(process.env.HERD_LIVE_MODEL+'/interrupt',{method:'POST'});
    await page.click('#new-thread');await page.type('#message','LIVE_INTERRUPTED_CASE');await page.click('#send');
    await page.waitForFunction(()=>document.querySelector('.model-cycle[data-state="interrupted"]')&&document.querySelector('.message[data-kind="answer"]'),{timeout:20000});
    assert.equal(await page.$eval('.cycle-text',n=>n.hidden),false,'The terminal failure must keep the partial text visible');
    assert.match(await page.$eval('.cycle-text',n=>n.textContent),/Public streamed prefix/);
    assert.deepEqual(errors,[]);
    await writeFile(out+'/result.json',JSON.stringify({result:'pass',earlyPublicText:true,partialNotFinal:true,
        fragmentedToolCall:true,clarificationResumed:true,cycles:2,reloadPreserved:true,interruptedTextVisible:true,results,errors,realModelRequests:0},null,2));
    console.log('PASS: real gateway/MAF early text, fragmented clarification, two cycles, reload and eight responsive appearances.');
} finally {await browser.close();}
