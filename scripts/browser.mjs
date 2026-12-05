import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
const browser=await chromium.launch({headless:true});
try {
 const page=await browser.newPage({viewport:{width:1360,height:1000},reducedMotion:'reduce'});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:8769');await page.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('Completed'));
 assert.equal(await page.locator('#metrics tr').count(),3);
 await page.locator('#seed').fill('3020');assert.equal(await page.locator('#download').isDisabled(),true);
 await page.locator('#family').selectOption('hot_room');await page.locator('#run').click();await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('Completed hot_room, seed 3020'));
 const downloadPromise=page.waitForEvent('download');await page.locator('#download').click();const download=await downloadPromise;
 const result=JSON.parse(await fs.readFile(await download.path(),'utf8'));assert.equal(result.seed,3020);assert.equal(result.family,'hot_room');
 await page.locator('#time').fill('200');await page.locator('#time').dispatchEvent('input');assert.equal(await page.locator('#timevalue').textContent(),'50.25 s');
 await page.locator('#policy').selectOption('fixed');assert.equal(await page.locator('#temp').textContent(),result.results.fixed.history[200].temperature_c.toFixed(1));
 await page.route('**/api/run',route=>route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'Test outage'})}));
 await page.locator('#run').click();await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('Test outage'));assert.equal(await page.locator('#download').isDisabled(),true);
 await page.unroute('**/api/run');await page.locator('#run').click();await page.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('Completed'));assert.equal(await page.locator('#download').isEnabled(),true);
 await page.locator('#failure').click();await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('Completed overload, seed 3014'));
 await page.locator('#policy').selectOption('learned');await page.locator('#time').fill('280');await page.locator('#time').dispatchEvent('input');
 await page.screenshot({path:'docs/images/demo-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});await page.screenshot({path:'docs/images/demo-mobile.png',fullPage:true});
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 assert.deepEqual(errors,[]);console.log('PASS: replay, dirty export, JSON provenance, scrub, controller selection, failure/recovery, mobile overflow, no page errors');
} finally {await browser.close();}
