// Hold a real loopback response to exercise the pending and retry paths without external calls.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const out=process.env.EVIDENCE_DIR||'/tmp/v7';
fs.mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch();
  try {
    for(const width of [390,1366]){
      const p=await browser.newPage({viewport:{width,height:width===390?844:768},
        reducedMotion:width===390?'reduce':'no-preference'});
      p.setDefaultTimeout(6000);
      await p.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
      await p.route('**/config.js',r=>r.fulfill({contentType:'application/javascript',body:'window.CAMPUS_FIT_CONFIG={apiBaseUrl:"http://127.0.0.1:8011"}'}));
      let count=0;
      let release;
      const held=new Promise(resolve=>{release=resolve;});
      await p.route('**/api/chat',async r=>{
        const n=++count;
        const response=await r.fetch();
        if(n===1) await held;
        if(n===2) return r.fulfill({response,json:{kind:'fallback',failure:'invalid_response',message:'',state:{}}});
        if(n===3) return r.fulfill({response,json:{kind:'fallback',failure:'provider',message:'',state:{}}});
        return r.fulfill({response});
      });
      await p.goto('http://127.0.0.1:4173/app/');
      const question='국가근로 장학금 언제까지 신청해?';
      const button=name=>p.getByRole('button',{name,exact:true});
      await p.getByLabel('찾는 혜택').fill(question);
      await p.locator('.ku-education summary').click();
      await p.getByLabel('학년',{exact:true}).selectOption('3');
      await button('찾아보기').click();
      await p.getByText(question,{exact:true}).waitFor();
      await p.getByText(/3학년/).first().waitFor();
      const status=p.locator('.thinking [aria-hidden]');
      await status.waitFor();
      const first=await status.innerText();
      await p.waitForTimeout(350);
      await p.screenshot({path:out+'/pending-'+width+'.png'});
      if(width===1366){
        await p.waitForTimeout(2500);
        assert.notEqual(await status.innerText(),first);
        await p.getByText(/조금 더 시간이 필요해요/).waitFor({timeout:7000});
      } else assert.equal(await status.evaluate(e=>getComputedStyle(e).animationName),'none');
      await button('생성 중지').click();
      release();
      const input=p.getByLabel('대화 답변');
      assert.equal(await input.inputValue(),question);
      await button('다시 시도').click();
      await p.getByText(/공식 자료와 답변/).waitFor();
      assert.equal(await p.locator('.generated-answer').count(),0);
      await button('다시 시도').click();
      await p.getByText(/AI 응답을 받지/).waitFor();
      assert.equal(await input.inputValue(),question);
      await button('다시 시도').click();
      await p.locator('.generated-answer .citation').first().waitFor();
      assert.equal(await p.locator('.conversation-turn').count(),1);
      await input.fill('가\n나\n다\n라\n마\n바');
      await input.press('Shift+Enter');
      assert.equal(count,4);
      assert.ok((await input.boundingBox()).height<=120);
      await p.close();
      console.log(width,'pending, motion, stop, failed validation, retry, textarea OK');
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
