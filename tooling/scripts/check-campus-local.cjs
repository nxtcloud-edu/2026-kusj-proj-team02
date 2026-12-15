// Local MySQL seeded with the December 2026 KU notices and the loopback stub API.
const {chromium} = require('playwright');
const Axe = require('@axe-core/playwright').default;
const assert = require('node:assert/strict');
const fs = require('node:fs');
const out = process.env.EVIDENCE_DIR || '/tmp/ku02';
fs.mkdirSync(out, {recursive:true});
(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width,height] of [[320,740],[1024,768],[390,844],[1366,768],[768,1024],[1440,940]]) {
      const context = await browser.newContext({viewport:{width,height}, reducedMotion:'reduce'});
      const p = await context.newPage();
      p.setDefaultTimeout(5000);
      const errors = [];
      p.on('pageerror', e=>errors.push(e.message));
      await p.route('**/*', r=> /^https?:/.test(r.request().url()) && new URL(r.request().url()).hostname !== '127.0.0.1' ? r.abort() : r.continue());
      await p.route('**/config.js',r=>r.fulfill({contentType:'application/javascript',body:'window.CAMPUS_FIT_CONFIG={apiBaseUrl:"http://127.0.0.1:8011"}'}));
      const button = name=>p.getByRole('button',{name,exact:true});
      const dialog = p.getByRole('dialog');
      async function check(stage) {
        await p.screenshot({path:out+'/'+stage+'-'+width+'.png'});
        assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),stage);
        const audit = await new Axe({page:p}).analyze();
        assert.deepEqual(audit.violations.map(v=>[v.id,v.nodes[0].target,v.nodes[0].failureSummary]),[],stage);
      }
      await p.goto('http://127.0.0.1:4173/app/');
      await p.locator('.ku-today').waitFor();
      await check('home');
      assert.equal(await p.locator('.ku-education select option').count(),6);
      async function send(text,first=false) {
        await p.getByLabel(first?'찾는 혜택':'대화 답변').fill(text);
        const wait = p.waitForResponse(r=>r.url().endsWith('/api/chat') && r.request().method()==='POST');
        await button(first?'찾아보기':'보내기').click();
        const result = await readTurn(await wait);
        assert.ok(result.generated);
        await p.locator('.pending-turn').waitFor({state:'detached'});
        await p.locator('.conversation-turn').last().getByText(text,{exact:true}).first().waitFor();
        return result;
      }
      const first = await send('소득 분위 제약 없이 성적만 높은 학생이 받을 수 있는 장학금 있어?',true);
      assert.equal(first.state.offer,'public');
      await send('이공계 우수 장학금도 있다던데');
      const last = await send('지금 신청은 불가능하지?');
      assert.deepEqual(last.state.schoolIds,['stem-two','stem-one']);
      assert.ok(!last.official);
      await check('school');
      if(width<1100){
        await button('학교 공고 2개 보기 ↑').click();
      }
      const list = width<1100 ? dialog : p.locator('aside');
      if (!await list.locator('.ku-open:visible').count())
        await list.locator('details.result-fold > summary').first().click();
      await list.locator('.ku-open:visible').first().click();
      await dialog.getByText('학교 공지 이력').waitFor();
      await check('detail');
      await dialog.locator('.ku-save').click();
      await button('실행 취소').click();
      await p.keyboard.press('Escape');
      if(width<1100) await p.keyboard.press('Escape');
      await button('다음 모집 관심에 추가').click();
      await button('관심 1').waitFor();
      await button('알림').click();
      await dialog.getByText('알림 미리보기').waitFor();
      await check('notifications');
      await p.keyboard.press('Escape');
      assert.equal((await send('응 찾아줘')).state.explore,'public');
      await check('public');
      await p.reload();
      await button('관심 1').click();
      await dialog.locator('.ku-list article').first().waitFor();
      await check('interests');
      await dialog.getByRole('button',{name:'근로',exact:true}).click();
      await dialog.getByRole('button',{name:/알림 [1-9]/}).click();
      await dialog.getByRole('button',{name:/관심 조건에 맞는 공고.*국가근로/}).first().click();
      await dialog.getByRole('link',{name:'공식 신청 사이트 ↗'}).waitFor();
      assert.ok(await dialog.locator('a[href*="download.do"]').count()>0);
      await p.keyboard.press('Escape');
      await dialog.getByRole('button',{name:'관심 1'}).click();
      await button('이 기기 관심·알림·대화 모두 삭제').click();
      assert.equal(await p.evaluate(()=>localStorage.getItem('dondream.ku.v1')),null);
      if(width===390) {
        await p.evaluate(()=>localStorage.setItem('dondream.ku.v1',JSON.stringify({
          ids:['ku-269645','ku-258178','mirae'],seen:[],tags:[],done:['obsolete']
        })));
        await p.reload();
        await button('관심 2').waitFor();
        const migrated=await p.evaluate(()=>JSON.parse(localStorage.getItem('dondream.ku.v1')));
        assert.deepEqual(migrated.ids,['stem-two','mirae']);
        assert.ok(!('done' in migrated));
        await p.getByRole('button',{name:/알림 [1-9]/}).click();
        await dialog.getByRole('button',{name:/미래로장학금 준비/}).click();
        await dialog.getByRole('link',{name:'공식 신청 사이트 ↗'}).waitFor();
      }
      assert.deepEqual(errors,[]);
      console.log(width,'school → detail → undo → alerts → public → return OK');
      await context.close();
    }
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});

async function readTurn(response) {
  if (!(response.headers()['content-type']||'').includes('ndjson')) return response.json();
  return JSON.parse((await response.text()).trim().split('\n').at(-1)).turn;
}
