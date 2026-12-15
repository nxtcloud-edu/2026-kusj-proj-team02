const {chromium}=require('playwright');
const Axe=require('@axe-core/playwright').default;
const assert=require('node:assert/strict');
const fs=require('node:fs');
const out=process.env.EVIDENCE_DIR||'/tmp/v8';
fs.mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch();
  try {
    for(const width of [390,1366,320,768,1024,1440]){
      const context=await browser.newContext({viewport:{width,height:width<600?844:768},reducedMotion:'reduce'});
      const page=await context.newPage(); page.setDefaultTimeout(5000);
      await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
      await page.route('**/config.js',r=>r.fulfill({contentType:'application/javascript',body:'window.CAMPUS_FIT_CONFIG={apiBaseUrl:"http://127.0.0.1:8011"}'}));
      await page.goto('http://127.0.0.1:4173/app/');
      const button=name=>page.getByRole('button',{name,exact:true});
      const send=async(text,first=false)=>{
        if(text) await page.getByLabel(first?'찾는 혜택':'대화 답변').fill(text);
        const wait=page.waitForResponse(r=>r.url().endsWith('/api/chat')&&r.request().method()==='POST');
        if(text) await button(first?'찾아보기':'보내기').click();
        else await page.locator('.topic-nav').getByRole('button',{name:'장학금'}).click();
        const response=await readTurn(await wait);
        assert.ok(response.generated,text);
        await page.locator('.pending-turn').waitFor({state:'detached'});
        return response;
      };
      if (process.env.MAJOR) {
        await page.route('**/api/education/majors?*',r=>r.fulfill({json:{results:[{id:'U04080300598',name:'인공지능사이버보안학과'}]}}));
        const first=await send('우리 학교에서 내 학과와 심화전공 및 내 학년에 맞는 지원금, 혜택들을 모두 알고싶어',true);
        assert.equal(first.searchSummary.needsMajor,true);
        assert.equal(first.question.field,'majorId');
        assert.equal(await button('학과·학년 입력하기').count(),0);
        await page.getByLabel('대화 답변').fill('사이버');
        const wait=page.waitForResponse(r=>r.url().endsWith('/api/chat')&&r.request().method()==='POST');
        await button('인공지능사이버보안학과').waitFor();
        await page.screenshot({path:out+'/academic-'+width+'.png'});
        await button('인공지능사이버보안학과').click();
        const year=await readTurn(await wait);
        await page.locator('.pending-turn').waitFor({state:'detached'});
        assert.equal(year.question.field,'yearLevel');
        assert.equal((await send('5학년')).question.field,'yearLevel');
        assert.equal((await send('3학년')).question.field,'majorTrack');
        const result=await send('심화전공');
        assert.equal(result.state.education.majorName,'인공지능사이버보안학과');
        assert.equal(result.state.education.yearLevel,3);
        assert.ok(result.scholarships.some(c=>c.id==='secu173-267486' && c.resultGroup==='past'));
        assert.equal(await page.getByRole('dialog').count(),0);
        const past=page.locator('.conversation-turn').last().locator('.result-fold').filter({hasText:'지난 모집'});
        await past.locator('summary').click();
        await past.getByText(/정보보호특성화대학 신입생 모집/).first().scrollIntoViewIfNeeded();
        await page.screenshot({path:out+'/department-'+width+'.png'});
        const next=await send('우리 학교 장학금');
        assert.ok(next.scholarships.length && next.scholarships.every(c=>c.category==='교내'));
        const last=page.locator('.conversation-turn').last();
        assert.equal(await last.getByText(/학과 전용 게시판 전체/).count(),0);
        assert.equal(await last.locator('.result-fold').filter({hasText:'추가 확인'}).locator('.ku-open').count(),next.resultGroups.unverified.length);
        assert.ok(!await last.locator('.result-fold').filter({hasText:'추가 확인'}).getByText(/마감|공지 예상/).count());
        await page.screenshot({path:out+'/scope-'+width+'.png'});
        await context.close();
        console.log(width,'scope OK');
        continue;
      }
      if (process.env.V10) {
        await page.route('**/api/education/majors?*',r=>r.fulfill({json:{results:[{id:'env',name:'환경시스템공학과'}]}}));
        await page.locator('.ku-education summary').click();
        await page.getByLabel('학과 검색').fill('환경');
        await button('환경시스템공학과').click();
        await page.getByLabel('학년',{exact:true}).selectOption('3');
        const personal=await send('우리 학교에서 내 학과와 심화전공 및 내 학년에 맞는 지원금, 혜택들을 모두 알고싶어',true);
        assert.equal(personal.state.education.majorName,'환경시스템공학과');
        assert.equal(personal.state.education.yearLevel,3);
        assert.equal(personal.question.field,'majorTrack');
        assert.ok((await send('심화전공')).resultGroups.forecast.includes('environment'));
        const fold=page.locator('.ku-brief .result-fold').filter({hasText:'관련 대안'}).first();
        assert.equal(await fold.getAttribute('open'),null);
        await fold.locator('summary').click();
        await fold.locator('.ku-open').first().waitFor();
        await fold.locator('summary').click();
        await page.screenshot({path:out+'/personal-'+width+'.png'});
        await button('내 조건 수정').click();
        const panel=page.getByRole('dialog',{name:'내 조건 수정'});
        await panel.getByLabel('전공 이수 유형').selectOption('심화전공');
        const request=page.waitForResponse(r=>r.url().endsWith('/api/chat')&&r.request().method()==='POST');
        await button('조건 적용하기').click();
        const edited=await readTurn(await request);
        assert.equal(edited.state.education.majorTrack,'심화전공');
        await page.locator('.pending-turn').waitFor({state:'detached'});
        const current=await send('지금 신청 가능한 이공계 장학금만');
        assert.deepEqual(current.scholarships,[]);
        assert.equal(await page.locator('aside .ku-open:visible').count(),0);
        const audit=await new Axe({page}).analyze();
        assert.deepEqual(audit.violations.map(v=>[v.id,v.nodes[0].target]),[]);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await context.close();
        console.log(width,'personal OK');
        continue;
      }
      if (process.env.FRESHNESS) {
        const initial=await send('해외연수를 가고싶은데 관련된 프로그램이나 혜택, 지원금, 장학금이 있어?',true);
        const latest=await send('너무 오래된건데? 지금 모집을 하고있는거나 모집 예정인건 없어?');
        for (const t of [initial,latest]) {
          assert.equal(t.subject,'해외연수');
          assert.deepEqual(t.scholarships,[]);
          assert.equal(t.state.explore,'school');
          assert.equal(t.state.offer,'public');
        }
        assert.equal(await page.locator('.ku-line').count(),0);
        await page.screenshot({path:out+'/fresh-'+width+'.png'});
        await context.close();
        console.log(width,'freshness OK');
        continue;
      }
      if (process.env.V9) {
        const exchange=await send('교환학생 프로그램과 해외교환 장학금이 궁금해',true);
        assert.equal(exchange.subject,'교환학생');
        assert.ok(exchange.programs.length && exchange.relatedBenefits.includes('mirae-exchange'));
        await page.screenshot({path:out+'/exchange-'+width+'.png'});
        await send('일본으로 가고 싶어');
        await send('노트북 할인 있어?');
        const back=await send('아까 교환학생으로 돌아가자');
        assert.equal(back.state.destination,'일본');
        const watched=await send('다음 모집 관심에 추가');
        assert.deepEqual(watched.watchIds,['mirae-exchange']);
        await page.getByRole('button',{name:/관심 1/}).first().click();
        await page.getByRole('dialog').getByText('미래에셋 해외교환 장학생',{exact:true}).first().waitFor();
        await page.screenshot({path:out+'/watch-'+width+'.png'});
        const audit=await new Axe({page}).analyze();
        assert.deepEqual(audit.violations.map(v=>[v.id,v.nodes[0].target]),[]);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await context.close();
        console.log(width,'exchange OK');
        continue;
      }
      await send('이공계 우수 장학금',true);
      await send('근데 노트북 할인은 있어?');
      const apple=await send('신청 방법');
      assert.ok(apple.components.some(c=>c.type==='steps'));
      await page.locator('.answer-detail').last().waitFor();
      await page.screenshot({path:out+'/steps-'+width+'.png'});
      await send('통학비를 아끼고 싶어');
      const back=await send(null);
      assert.deepEqual(back.state.schoolIds,['stem-two','stem-one']);
      await page.locator('.topic-nav button[aria-pressed=true]').getByText('장학금').or(page.locator('.topic-nav button[aria-pressed=true]').filter({hasText:'장학금'})).first().waitFor();
      assert.equal(await page.locator('.topic-nav button').count(),3);
      assert.ok(!await page.locator('aside').getByText('Apple 교육 할인 스토어').count());
      await page.screenshot({path:out+'/resume-'+width+'.png'});
      const axe=await new Axe({page}).analyze();
      assert.deepEqual(axe.violations.map(v=>[v.id,v.nodes[0].target]),[]);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await context.close();
      console.log(width,'OK');
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

async function readTurn(response) {
  if (!(response.headers()['content-type']||'').includes('ndjson')) return response.json();
  return JSON.parse((await response.text()).trim().split('\n').at(-1)).turn;
}
