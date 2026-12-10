// Run against tooling/local-api.py and the production preview; no AWS calls.
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;
const assert = require('node:assert/strict');
const fs = require('node:fs');
const out = process.env.EVIDENCE_DIR || '/tmp/dondream-solo-evidence';
fs.mkdirSync(out,{recursive:true});
(async () => {
 const browser = await chromium.launch({headless:true});
 try {
  for (const width of [390,768,1440]) {
   const context = await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});
   const page = await context.newPage();
   const errors=[];let calls=0;
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(r.url().includes(':8008/api/'))calls++;});
   await page.route('**/config.js',route=>route.fulfill({contentType:'application/javascript',body:'window.CAMPUS_FIT_CONFIG={apiBaseUrl:"http://127.0.0.1:8008"}'}));
   await page.goto('http://127.0.0.1:4173/');
   assert.equal(await page.getByRole('link',{name:'혜택 찾기'}).count(),1);
   await page.goto('http://127.0.0.1:4173/app/');
   assert.equal(await page.getByRole('button',{name:'내 계정'}).count(),0);
   await page.getByRole('button',{name:'재학생 · 만 23세 · 대한민국 국적'}).click();
   await page.getByRole('button',{name:'확인하고 적용',exact:true}).click();
   const input = page.getByRole('textbox',{name:'대화 답변'});
   const badge = page.getByRole('button',{name:'4구간',exact:true});
   await badge.waitFor();
   const before=calls; await badge.focus(); await page.keyboard.press('Enter');
   assert.equal(await input.inputValue(),'4구간');assert.equal(calls,before);
   assert.ok(await input.evaluate(el=>document.activeElement===el));
   await page.screenshot({path:`${out}/${width}-suggestions.png`,fullPage:true});
   for (const text of ['5구간','88점','참여 지역에 살아요']) {
    await input.fill(text);await page.getByRole('button',{name:'보내기',exact:true}).click();
    await page.getByRole('button',{name:'확인하고 적용',exact:true}).click();
   }
   await page.getByRole('heading',{name:'조건에 맞춰 혜택을 확인했어요'}).waitFor();
   const history=page.locator('.conversation-history');
   assert.ok(await history.evaluate(element=>element.scrollHeight-element.clientHeight-element.scrollTop<=80));
   let section=page.getByRole('region',{name:'추천 결과'}).last();
   await section.getByRole('button',{name:/지원 가능.*K-패스/}).click();
   const dialog=page.getByRole('dialog',{name:'혜택 상세'});
   assert.equal(await dialog.getByRole('link',{name:'공식 신청 안내'}).getAttribute('href'),'https://korea-pass.kr/');
   await dialog.getByText('로컬 계약 검증용 근거입니다.').waitFor();
   await page.keyboard.press('Escape');
   assert.ok(await section.getByRole('button',{name:/지원 가능.*K-패스/}).evaluate(el=>el===document.activeElement));
   await section.getByRole('button',{name:'필터·정렬'}).click();
   const filters=page.getByRole('dialog');await filters.getByRole('button',{name:'교통',exact:true}).click();
   await filters.getByRole('button',{name:'이 응답에 적용'}).click();
   assert.equal(await section.locator('.conversation-card').count(),1);
   await history.evaluate(element=>{element.scrollTop=0;element.dispatchEvent(new Event('scroll'));});
   const priorScroll=await history.evaluate(element=>element.scrollTop);
   await input.fill('필터 해제');await page.getByRole('button',{name:'보내기',exact:true}).click();
   await page.getByRole('region',{name:'추천 결과'}).nth(1).waitFor();
   assert.equal(await history.evaluate(element=>element.scrollTop),priorScroll);
   assert.equal(await page.getByRole('region',{name:'추천 결과'}).first().locator('.conversation-card').count(),1);
   section=page.getByRole('region',{name:'추천 결과'}).last();
   assert.equal(await section.locator('.conversation-card').count(),4);
   await section.getByRole('button',{name:'추천 이유 쉽게 보기'}).click();
   await section.getByText(/로컬 모델 대역 응답입니다/).waitFor();
   const accessibility=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze();
   assert.deepEqual(accessibility.violations.map(v=>({id:v.id,nodes:v.nodes.length})),[]);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await section.evaluate(element=>element.scrollIntoView({block:'start'}));
   await page.screenshot({path:`${out}/${width}-results.png`,fullPage:true});
   await input.fill('장애');await page.getByRole('button',{name:'보내기',exact:true}).click();
   await page.getByRole('button',{name:'자연어 이해 다시 시도'}).waitFor();
   assert.equal(await input.inputValue(),'장애');
   await page.getByRole('button',{name:'오프라인 예시로 새로 시작'}).click();
   await page.getByRole('heading',{name:'학자금 지원구간은 몇 구간인가요?'}).waitFor();
   const offlineCalls=calls;
   for(const text of ['4','88','예']){await input.fill(text);await page.getByRole('button',{name:'보내기',exact:true}).click();}
   await page.getByRole('heading',{name:'조건에 맞춰 혜택을 확인했어요'}).waitFor();
   assert.equal(calls,offlineCalls);assert.deepEqual(errors,[]);
   console.log(JSON.stringify({width,api:'real-local-mysql',model:'double',awsCalls:0,axeViolations:0,errors,flows:'badge/edit/confirm/evidence/filter/2-messages/scroll/explanation/failure/offline'}));
   await context.close();
  }
 } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
