// Exercise the interest-first onboarding and persistent recommendations against a loopback API.
// The local API guard rejects non-loopback databases and disables AWS SDK calls.
const { chromium } = require('playwright');
const AxeBuilder = require('@axe-core/playwright').default;
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const origin = process.env.WEB_ORIGIN || 'http://127.0.0.1:4173';
const apiOrigin = process.env.API_ORIGIN || 'http://127.0.0.1:8010';
const evidenceDir = path.resolve(process.env.EVIDENCE_DIR || '/tmp/dondream-onb05-evidence');
const viewports = [
  { width: 390, height: 844, interest: 'example', scope: 'national' },
  { width: 768, height: 1024, interest: 'skip', scope: 'sejong' },
  { width: 1366, height: 768, interest: 'typed', scope: 'seoul' },
  { width: 1440, height: 940, interest: 'typed', scope: 'seoul' },
];

function isChatResponse(response) {
  return response.request().method() === 'POST' && new URL(response.url()).pathname === '/api/chat';
}

async function waitForChat(page, trigger, scrollToLatest = false) {
  const responsePromise = page.waitForResponse(isChatResponse);
  await trigger();
  const response = await responsePromise;
  assert.equal(response.status(), 200, `chat endpoint returned ${response.status()}`);
  const body = await readTurn(response);
  if (body.kind==='fallback') {
    await page.locator('#chat-error').waitFor();
    return body;
  }
  assert.ok(body.generated && body.paragraphs.length);
  await page.locator('.pending-turn').waitFor({state:'detached'});
  const latest = page.locator('.conversation-turn').last();
  await latest.locator('.generated-answer p').first().waitFor();
  assert.deepEqual(await latest.locator('.generated-answer p').evaluateAll(nodes=>nodes.map(p=>p.firstChild.textContent)),
    body.paragraphs.map(p=>p.text));
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  if (scrollToLatest) {
    const position = await page.locator('.conversation-history').evaluate(element => ({
      remaining: element.scrollHeight - element.scrollTop - element.clientHeight,
    }));
    assert.ok(position.remaining <= 80, `latest reply should be visible; ${position.remaining}px remain below it`);
  }
  return body;
}

async function sendMessage(page, text) {
  return waitForChat(page, async () => {
    await page.getByRole('textbox', { name: '대화 답변' }).fill(text);
    await page.getByRole('button', { name: '보내기', exact: true }).click();
  }, true);
}

async function skipCurrent(page) {
  return waitForChat(page, () => page.getByRole('button', { name: '모름 · 건너뛰기' }).click(), true);
}

async function chooseRadio(page, label) {
  return page.locator('label.onboarding-choice').filter({ hasText: label }).click();
}

(async () => {
  fs.mkdirSync(evidenceDir, { recursive: true });
  const health = await fetch(`${apiOrigin}/health`);
  assert.equal(health.status, 200, 'start tooling/local-api.py in loopback stub mode first');
  const browser = await chromium.launch({ headless: true });
  try {
    for (const viewport of viewports) {
      const context = await browser.newContext({ viewport: { width: viewport.width, height: viewport.height }, reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = [];
      const externalRequests = [];
      const chatRequests = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('request', request => {
        const url = new URL(request.url());
        if (url.protocol.startsWith('http') && !['127.0.0.1', 'localhost'].includes(url.hostname)) externalRequests.push(url.origin);
        if (isChatResponse({ request: () => request, url: () => request.url() })) {
          try { chatRequests.push(JSON.parse(request.postData() || '{}')); } catch { /* surfaced by the response assertions */ }
        }
      });
      await page.route('**/*', route => {
        const url = new URL(route.request().url());
        return url.protocol.startsWith('http') && !['127.0.0.1', 'localhost'].includes(url.hostname)
          ? route.abort()
          : route.continue();
      });
      await page.route('**/config.js', route => route.fulfill({
        contentType: 'application/javascript',
        body: `window.CAMPUS_FIT_CONFIG={apiBaseUrl:${JSON.stringify(apiOrigin)}}`,
      }));
      await page.route('**/api/education/majors**', route => viewport.width === 768
        ? route.fulfill({ status: 503, contentType: 'application/json', body: '{"detail":"education lookup unavailable"}' })
        : route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ results: [
          { id: 'U04080100292', name: '컴퓨터융합소프트웨어학과' },
        ] }) }));

      await page.goto(`${origin}/`);
      await page.getByRole('link', { name: '혜택 찾기' }).click();
      await page.getByRole('button', {name:/기본 정보 입력으로 시작/}).click();
      await page.getByRole('heading', { name: /먼저 꼭 필요한 정보만/ }).waitFor();
      assert.equal(await page.getByText('현재 거주 지역', { exact: false }).count(), 0);
      await page.locator('.onboarding-campus-notice').getByText('고려대학교 세종캠퍼스', { exact: true }).waitFor();
      assert.equal(await page.getByRole('button', { name: '내 계정' }).count(), 0);
      await page.screenshot({ path: path.join(evidenceDir, `onb05-basic-${viewport.width}.png`), fullPage: true });

      if (viewport.width <= 1023) {
        await page.locator('.onboarding-optional summary').click();
        const majorInput = page.getByRole('textbox', { name: '학과 선택' });
        await majorInput.fill('컴퓨터');
        if (viewport.width === 390) {
          await page.getByRole('option', { name: '컴퓨터융합소프트웨어학과' }).waitFor();
          await page.getByRole('option', { name: '컴퓨터융합소프트웨어학과' }).click();
          await page.locator('#year-level').selectOption('3');
          await page.locator('#admission-year').selectOption('2022');
        } else {
          await page.getByRole('alert').filter({ hasText: '학과 검색을 사용할 수 없어요' }).waitFor();
          assert.equal(await majorInput.isEnabled(), true, 'major search failure must not block onboarding');
        }
        if (viewport.interest === 'skip') await page.locator('.onboarding-query input').fill('세종 청년 지원');
      }

      await chooseRadio(page, '재학 중');
      await chooseRadio(page, '대한민국');
      await page.locator('input[type="date"]').fill('2000-01-01');

      let response = await waitForChat(page, () => page.getByRole('button', { name: '혜택 찾기 시작' }).click());
      assert.equal(response.kind, 'question');
      assert.ok(!response.assistantMessage);
      const onboardRequest = chatRequests.findLast(request => request.action === 'onboard');
      assert.ok(onboardRequest, 'basic information should start the chat endpoint directly');
      assert.equal(onboardRequest.state.education.universityId, '0000070');
      assert.equal(onboardRequest.state.education.universityName, '고려대학교 세종캠퍼스');
      assert.equal(JSON.stringify(onboardRequest).includes('2000-01-01'), false, 'birth date stays in browser memory');
      assert.equal(Object.hasOwn(onboardRequest.state.profile, 'residenceRegion'), false);
      if (viewport.width === 390) {
        assert.equal(onboardRequest.state.education.majorId, 'U04080100292');
        assert.equal(onboardRequest.state.education.yearLevel, 3);
        assert.equal(onboardRequest.state.education.admissionYear, 2022);
      }

      if (viewport.interest === 'example') {
        assert.equal(response.question.field, 'query', 'empty interest must be asked in chat');
        await page.screenshot({ path: path.join(evidenceDir, `onb05-interest-${viewport.width}.png`) });
        const example = page.locator('.suggested-reply').first();
        await example.waitFor();
        const label = await example.textContent();
        await example.click();
        assert.equal(await page.getByRole('textbox', { name: '대화 답변' }).inputValue(), label);
        response = await waitForChat(page, () => page.getByRole('button', { name: '보내기', exact: true }).click(), true);
        assert.equal(response.state.queryConfirmed, true);
      } else if (viewport.interest === 'skip') {
        assert.equal(response.state.regionScope, 'sejong');
        assert.notEqual(response.question.field, 'query', 'prefilled interest should skip the interest question');
      } else {
        assert.equal(response.question.field, 'query');
        response = await sendMessage(page, '서울 교통비 지원');
        assert.equal(response.state.regionScope, 'seoul');
        assert.notEqual(response.question.field, 'query');
      }

      if (viewport.width === 390) {
        response = await sendMessage(page, '통학 교통비');
        assert.equal(response.question.field, 'participatingRegion');
      }
      const fieldsAsked = [];
      while (response.kind === 'question') {
        const field = response.question.field;
        assert.notEqual(field, 'query', 'interest confirmation must happen before condition questions');
        assert.ok(!fieldsAsked.includes(field), `condition ${field} must not be repeated`);
        fieldsAsked.push(field);
        if (fieldsAsked.length === 1) {
          await page.screenshot({ path: path.join(evidenceDir, `onb05-condition-${viewport.width}.png`) });
        }
        assert.ok(response.recommendation.results.length, 'pending candidates');
        const visible = await page.evaluate(() => {
          const question = [...document.querySelectorAll('.generated-answer p')].at(-1).getBoundingClientRect();
          const history = document.querySelector('.conversation-history').getBoundingClientRect();
          return question.top >= history.top && question.bottom <= history.bottom && history.bottom <= document.querySelector('.conversation-composer').getBoundingClientRect().top;
        });
        assert.ok(visible, 'question must be visible above composer');
        assert.equal(await page.locator('.onboarding-answer').count(), 0, 'conditions must be asked in chat, not a form');
        if (fieldsAsked.length === 1) {
          const invalid = await sendMessage(page, '999');
          assert.ok(invalid.state.retryCount);
          assert.deepEqual(invalid.state.profile, response.state.profile);
          assert.equal(invalid.question.field, field);
          await page.screenshot({path: path.join(evidenceDir, `chat10-validation-${viewport.width}.png`)});
        }
        response = await skipCurrent(page);
        if (response.kind === 'question') assert.notEqual(response.question.field, field);
        assert.ok(fieldsAsked.length <= 3, 'condition flow should stay bounded by catalog fields');
      }
      assert.equal(response.kind, 'results');
      assert.equal(response.recommendation.saved, false);
      assert.ok(response.recommendation.results.length > 0, 'local catalog returns recommendation cards');
      assert.equal(response.state.regionScope, viewport.scope);

      let resultRoot;
      if (viewport.width <= 1023) {
        const openResults = page.getByRole('button', { name: /맞춤 혜택 \d+개 보기/ });
        await openResults.waitFor();
        await openResults.click();
        const dialog = page.getByRole('dialog', { name: '맞춤 혜택' });
        await dialog.getByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' }).waitFor();
        await dialog.getByRole('region', { name: '추천 결과' }).waitFor();
        resultRoot = dialog.getByRole('region', { name: '추천 결과' });
        await page.screenshot({ path: path.join(evidenceDir, `onb05-results-${viewport.width}.png`) });
        assert.ok(await resultRoot.locator('.conversation-result-card').count() > 0);
        await dialog.getByRole('button', { name: '대화로 돌아가기' }).click();
      } else {
        resultRoot = page.getByRole('region', { name: '추천 결과' });
        await resultRoot.waitFor();
        await resultRoot.getByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' }).waitFor();
        await page.screenshot({ path: path.join(evidenceDir, `onb05-results-${viewport.width}.png`), fullPage: true });
        assert.ok(await resultRoot.locator('.conversation-result-card').count() > 0);
      }

      const beforeFollowup = response.recommendation.results.length;
      const followup = await sendMessage(page, '첫 번째 혜택의 추천 이유를 설명해줘');
      assert.equal(followup.kind, 'results');
      assert.ok(followup.sources.some(s=>s.url===followup.references[0].officialUrl));
      assert.equal(followup.references[0].id, response.recommendation.results[0].id);
      assert.equal(followup.recommendation.results.length, beforeFollowup);
      if (viewport.width <= 1023) {
        await page.getByRole('button', { name: /맞춤 혜택 \d+개 보기/ }).click();
        resultRoot = page.getByRole('dialog', { name: '맞춤 혜택' }).getByRole('region', { name: '추천 결과' });
      } else resultRoot = page.getByRole('region', { name: '추천 결과' });
      await resultRoot.getByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' }).waitFor();
      assert.ok(await resultRoot.locator('.conversation-result-card').count() > 0, 'results remain beside the continuing chat');

      const accessibility = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze();
      assert.deepEqual(accessibility.violations.map(violation => ({ id: violation.id, nodes: violation.nodes.length })), []);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'no page-wide horizontal overflow');
      assert.ok(externalRequests.every(host => ['https://fonts.googleapis.com', 'https://fonts.gstatic.com'].includes(host)),
        `only blocked font requests may leave localhost at ${viewport.width}px`);
      assert.deepEqual(errors, [], `no browser errors at ${viewport.width}px`);
      console.log(JSON.stringify({
        width: viewport.width,
        interestFlow: viewport.interest,
        regionScope: response.state.regionScope,
        conditionFields: fieldsAsked,
        recommendations: beforeFollowup,
        resultPanel: viewport.width <= 1023 ? 'bottom-sheet' : 'persistent-rail',
        axeViolations: accessibility.violations.length,
        browserErrors: errors.length,
        blockedExternalRequests: externalRequests.length,
        awsCalls: 0,
      }));
      if (viewport.width <= 1023) await page.getByRole('button', { name: '대화로 돌아가기' }).click();
      const overview = await sendMessage(page, 'K-패스가 뭐야?');
      assert.ok(overview.sources.some(s=>s.name==="K-패스"));
      assert.doesNotMatch(overview.message, /판정 근거/);
      await page.screenshot({path: path.join(evidenceDir, `chat10-overview-${viewport.width}.png`)});
      const correction = await sendMessage(page, '판정 근거 말고 그게 뭔지 설명해줘');
      assert.ok(correction.sources.some(s=>s.name==="K-패스"));
      assert.ok(chatRequests.at(-1).history.at(-1).assistant===overview.message);
      if (viewport.width === 1366) {
        const kpass=page.locator('.conversation-card:visible').filter({hasText:'K-패스'});
        if (!await kpass.count()) await page.locator('.conversation-results:visible .result-fold').filter({hasText:'K-패스'}).locator('summary').first().click();
        await kpass.click();
        await page.locator('.estimate input').fill('50000');
        assert.match(await page.locator('.estimate output').innerText(), /15,000/);
        await page.getByRole('button', {name:'대화로 돌아가기'}).click();
        await page.getByRole('button', {name:'내 조건 수정'}).click();
        const editor = page.getByRole('dialog', {name:'내 조건 수정'});
        await editor.getByLabel('K-패스 참여 지역').selectOption('true');
        await editor.getByText('적용 전 예상 변화').waitFor();
        await waitForChat(page, () => editor.getByRole('button', {name:'조건 적용하기'}).click());
        await waitForChat(page, () => page.getByRole('button', {name:'조건 변경 되돌리기'}).click());
      }
      if (viewport.width === 1440) {
        const compare = await sendMessage(page, '국가장학금과 국가근로장학금 차이가 뭐야?');
        assert.equal(compare.references.length, 2);
        await page.locator('.comparison:visible').waitFor();
        await page.screenshot({path: path.join(evidenceDir, 'chat07-compare-1440.png')});
        const none = await sendMessage(page, '항공권 할인');
        assert.equal(none.recommendation.results.length, 0);
        const failure = await sendMessage(page, '모델 장애');
        assert.equal(failure.kind, 'fallback');
        assert.equal(await page.getByRole('textbox', { name: '대화 답변' }).inputValue(), '모델 장애');
      }
      if (process.env.CHECK_PUBLIC_DATA === '1') {
        const notices = await sendMessage(page, '서울 청년 자격증 응시료 지원');
        assert.match(notices.official[0].name, /응시료/);
        const method = await sendMessage(page, '첫 번째 신청 방법은?');
        assert.equal(method.state.officialFocus, notices.official[0].id);
        assert.ok(method.sources.some(s=>s.name===notices.official[0].name));
        await page.screenshot({path: path.join(evidenceDir, `chat11-public-${viewport.width}.png`)});
      }
      const devices = await sendMessage(page, '전자기기를 좀 싸게 사고 싶어');
      assert.deepEqual(devices.recommendation.results.map(row => row.id), ['apple-education']);
      if (viewport.width <= 1023) await page.getByRole('button', { name: /맞춤 혜택/ }).click();
      if (devices.recommendation.results[0].status==='needs_review') {
        const fold=page.locator('.conversation-results:visible .result-fold').filter({hasText:'추가 확인 · 자격 조건'}).first();
        assert.equal(await fold.getAttribute('open'),null);
        await fold.locator('summary').click();
      }
      await page.locator('.conversation-card:visible').first().click();
      const detail = page.getByRole('dialog', { name: '혜택 상세' });
      await detail.getByRole('checkbox').first().check();
      assert.equal(await detail.getByRole('link', { name: '공식 신청 안내' }).getAttribute('href'), 'https://www.apple.com/kr-edu/store');
      await page.screenshot({path: path.join(evidenceDir, `chat07-detail-${viewport.width}.png`)});
      await context.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

async function readTurn(response) {
  if (!(response.headers()['content-type']||'').includes('ndjson')) return response.json();
  return JSON.parse((await response.text()).trim().split('\n').at(-1)).turn;
}
