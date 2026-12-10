# 현재 main의 설계-구현 적합성 검토

> **검토 기준 커밋:** `29c28e6d0f066215d02830a7e1741d50bca2123a` (`main`, `origin/main`)
>
> **주의:** 검토 시작 시 `docs/progress/han-yiso.md`에 있던 기존 변경은 이 검토에서 수정하지 않았다. 현재 저장소에서는 해당 기록이 `29c28e6`에 포함되어 있고, 작업 트리에는 이 새 검토 문서만 남아 있다.

현재 main은 게스트 대화, 결정론적 판정, 추천·정렬·필터, 상세·공식 링크, AI 설명 경계, MySQL·크롤러 구조를 로컬 구현 기준으로 대부분 갖추고 있다. `npm run verify`와 현재 환경의 API·crawler 단위/계약 테스트는 통과했다. 그러나 설계 계약에 명시된 공식 근거 청크 전달, DB 장애의 화면 구분, 결과 카드의 정보 우선순위, 직접 추천 API의 엄격한 입력 검증은 코드와 문서가 일치하지 않는다. AWS 배포·RDS·Bedrock·공개 URL은 현재 작업 규칙에 따라 실행하지 않았으므로 결함이 아니라 별도의 `AWS 미검증` 상태로 분리했다.

**Watch for:** **confirmed** 예시 답변 모델에는 공식 원문 청크가 전달되지 않는다. **confirmed** `/api/chat`의 503은 프론트에서 일반 연결 오류로만 표시된다. **confirmed** 결과 카드가 설계상 요구된 상태별 건수·확인일·공식 신청 행동을 직접 보여주지 않는다. **likely** 새 턴마다 끝으로 자동 스크롤하는 동작이 과거 메시지를 읽는 사용자의 위치 보존 요구와 충돌할 수 있다.

**Verdict**: NEEDS_CHANGES

## High-level view

게스트 핵심 흐름은 `LandingPage → AppPage → /api/chat → conversation.py → recommendations.py`로 연결되어 있다. 조건 확인 전에는 프로필을 적용하지 않고, 판정·마감·공식 URL은 서버 규칙과 카탈로그가 결정한다. 이 경계는 API·웹·Lambda 대역 테스트에서 확인된다.

MySQL 전환, JSON 임베딩, 공식 URL allowlist 크롤러, 청크 해시와 `crawl_runs`, 상태 우선 추천순은 저장소 구조와 현재 코드에 반영되어 있다. 다만 현재 세션에는 테스트용 MySQL이 없고 실제 RDS·Bedrock을 호출하지 않았으므로 데이터베이스 적재·공식 원문 검색·모델 품질은 로컬 대역 또는 기록된 과거 검증 이상으로 판정할 수 없다.

화면은 승인된 게스트 대화 흐름, 서버 생성 예시 배지, 결과별 필터, 상세 패널, 공식 신청 링크를 구현한다. **confirmed** 결과 카드가 최신 화면 명세의 상태별 결과 건수와 카드 수준의 확인일·공식 행동을 보여주지 않는다. **confirmed** `/api/chat` DB 오류의 복구 문구도 설계가 요구하는 오류 구분보다 일반적이다.

작업표의 단독 전환과 AWS 유보는 현재 main의 상태와 일치한다. 따라서 AWS 항목을 로컬 구현 실패로 집계하지 않았지만, `INT-05`, `INT-06`, `BE-MS-04`, `BE-MS-05`, `CHAT-02`가 완료되지 않은 이상 실제 발표 링크와 운영 완료 verdict는 낼 수 없다.

<details>
<summary>Issues (8)</summary>

1. **공식 청크 없는 예시 답변 생성** — **confirmed** `conversation.py`가 질문 관련 규칙·URL·sourceNote만 Lambda에 전달하고 공식 원문 청크를 전달하지 않는다. API 계약에 맞게 청크 ID와 최소 본문을 함께 전달하거나, 문서가 실제 입력 범위를 반영해야 한다.
2. **DB 503 화면 구분 누락** — **confirmed** `/api/chat`의 503과 네트워크/모델 오류가 `AppPage`에서 같은 문구로 표시된다. DB 장애, 자연어 해석 실패, 오프라인 전환을 별도 상태로 렌더링해야 한다.
3. **결과 카드 정보 계층 불일치** — **confirmed** 카드에는 상태별 건수, `verifiedAt`, 공식 신청 행동이 없고 상세 패널에서만 날짜·링크를 제공한다. 설계대로 카드에 핵심 신뢰 정보와 다음 행동을 넣거나 카드 요구사항을 문서에서 낮춰야 한다.
4. **직접 추천 API 입력 스키마 완화** — **confirmed** `/api/recommend`와 `/api/ai/explain`이 사용하는 `Profile`은 `studentStatus`, `citizenship`, `housing`을 임의 문자열로 받고 숫자도 비엄격하게 변환한다. `/api/chat`·`/api/recommend/step`과 같은 enum·strict 경계를 공유해야 한다.
5. **AI 설명 프롬프트의 검색 상태 손실** — **confirmed** API는 `searchStatus`를 Lambda payload에 넣지만 `buildPrompt`가 결과와 evidence만 모델 프롬프트에 포함한다. `empty`와 `unavailable`을 모델이 구분해야 한다는 계약을 지키려면 상태를 명시적으로 전달해야 한다.
6. **브라우저 E2E 재현 경로 불완전** — **confirmed** `check-local-flow.cjs`는 Playwright와 axe 패키지를 직접 require하지만 루트 `package.json`의 의존성·verify script에는 포함되지 않는다. 깨끗한 `npm ci`만으로 현재 기록된 390/768/1440px E2E를 재실행할 수 없다.
7. **현재 기준 문서의 과거 상태 혼재** — **confirmed** `SCREEN_DESIGN_BRIEF.md`, `TASKS.md`, `progress/han-yiso.md`에 현재 구현과 충돌하는 prototype/pgvector/저장 동의/협업 진행 상태가 역사 표기 없이 남아 있다. 단독 MySQL 기준과 완료 상태를 한 곳에서 읽을 수 있게 정리해야 한다.
8. **스크롤 위치 보존의 구현 불확실성** — **likely** `AppPage`는 턴 수가 늘 때마다 마지막 요소로 `scrollIntoView`한다. 설계가 요구하는 과거 메시지 열람 중 위치 보존을 보장하려면 사용자가 하단을 보고 있을 때만 자동 이동하는지 브라우저 검증이 필요하다.

</details>

## 판정 기준과 현재 Git 상태

이 검토에서는 다음 네 상태를 분리했다.

- **구현 완료**: 관련 코드 경계가 존재하고 문서의 사용자 동작을 구현한다.
- **로컬 검증 완료**: 현재 명령 또는 저장소에 기록된 독립 로컬 실행 증거가 있다. 대역을 사용한 검증은 실제 AWS 검증으로 승격하지 않는다.
- **AWS 미검증**: 현재 작업 규칙이 AWS 배포·호출을 유보하므로 실행하지 않은 항목이다.
- **미구현 또는 문서 불일치**: 코드가 계약을 충족하지 않거나 현재 기준 문서끼리 충돌하는 항목이다.

`git fetch --prune`는 성공했고 검토 기준 당시 `main`과 `origin/main`은 `32d05c6`이었다. 검토 중 기존 `docs/progress/han-yiso.md` 변경이 `29c28e6` 커밋으로 기록되었으며, 현재 `main`과 `origin/main`은 `29c28e6`에서 동일하다. 이 검토는 해당 progress 파일을 수정하지 않았고, 작업 트리에는 본 검토 문서만 남아 있다.

현재 작업 모드는 `AGENTS.md:L19-L24`의 2026-12-09 김민세 단독 개발·AWS 유보와 `docs/TASKS.md:L3-L13`, `L171-L176`의 현재 실행 규칙에 부합한다. `docs/TASKS.md:L144-L168`의 AWS 관련 작업은 `BLOCKED`/유보로 남아 있어 이를 미완료 구현으로 잘못 집계하지 않았다.

## 요구사항 대조 결과

### 작업 규칙·제품 범위

| 요구사항 | 판정 | 근거 |
|---|---|---|
| 최신 main에서 단독 진행 | **구현·로컬 검증 완료** | 현재 `main == origin/main`; `AGENTS.md:L19-L24`, `docs/TASKS.md:L3-L13`, `L171-L176` |
| React 19·TypeScript·Vite 정적 `/`, `/app/` | **구현·로컬 검증 완료** | `package.json:L6-L23`, `apps/web/vite.config.ts:L5-L15`, `apps/web/index.html:L1-L14`, `apps/web/app/index.html:L1-L15`; production preview에서 `/`·`/app/` 모두 HTTP 200 |
| 게스트·서버 미저장·회원 기능 제외 | **구현·로컬 검증 완료** | `AppPage.tsx:L61-L79`의 게스트 안내·탭 상태, `routes.py:L24-L49`의 조회 API, `docs/API.md:L223-L225`; 저장/인증 구현 import 없음, E2E 스크립트의 계정 버튼 부재 검사 `tooling/scripts/check-local-flow.cjs:L20-L22` |
| 결정론적 자격 판정과 `확인 필요` | **구현·로컬 검증 완료** | `eligibility.py:L35-L54`, `apps/web/src/domain/eligibility/evaluate.ts:L27-L74`, parity 테스트 `services/api/tests/test_eligibility.py` 및 `apps/web/src/domain/eligibility/evaluate.test.ts` |
| AWS 호출·배포는 현재 유보 | **AWS 미검증, 규칙 준수** | `AGENTS.md:L21-L24`, `docs/DEPLOYMENT.md:L1-L3`, `docs/TASKS.md:L144-L168` |

### MVP 소개 페이지·핵심 사용자 흐름

| 요구사항 | 판정 | 근거 |
|---|---|---|
| 랜딩의 문제·가치·흐름·신뢰·팀·CTA | **구현·로컬 검증 완료** | `LandingPage.tsx:L8-L17`; `LandingPage.test.tsx`는 핵심 heading, CTA, 미저장 안내를 확인한다. |
| 기본 정보와 추가 질문 | **구현·로컬 검증 완료** | `conversation.py:L179-L191`, `recommendations.py:L66-L89`, `AppPage.tsx:L70-L78`; `test_conversation.py`와 `AppPage.test.tsx`가 단계·재질문 방지를 확인한다. |
| 마감·확정 탈락 후보를 질문에서 제외하고 `unknown`을 재질문하지 않음 | **구현·로컬 검증 완료** | `recommendations.py:L70-L85`, `test_conversation.py`의 `test_recompute_and_skip`, `conversationModel.test.ts`의 unknown 회귀 |
| 세 상태·사유·기간·서류·공식 URL | **구현·로컬 검증 완료** | `eligibility.py:L35-L54`, `ConversationResults.tsx:L70-L90`, `ConversationResults.test.tsx`; 데이터 필드는 `catalog.json`과 `BenefitRecord`에 존재한다. |
| 추천순·마감순·최근 확인순과 네 종류 필터 | **구현·로컬 검증 완료** | API `recommendations.py:L18-L45`, 순위 `ranking.py:L36-L40`, 웹 필터 `ConversationResults.tsx:L41-L81`, `test_ranking.py:L47-L81`, `ConversationResults.filters.test.tsx` |
| 정상 0건·API 오류·DB 오류·검색 오류·오프라인 상태 | **부분 구현** | 검색 `empty/unavailable`은 `ConversationResults.tsx:L63-L78`에서 구분하고 오프라인·모델 fallback은 `AppPage.tsx:L66-L87`에서 처리한다. 그러나 **confirmed** `/api/chat` 503은 `AppPage.tsx:L39-L43`에서 일반 연결 오류로 합쳐진다. 세부 이슈 2 참조 |
| 소개 페이지의 안정적인 발표 URL과 QR | **AWS 미검증** | 범위는 `MVP_SCOPE.md:L7-L13`; 실제 URL·QR은 `docs/TASKS.md:L13`, `L167-L168`에서 유보되어 있다. |
| 명확히 지원 가능/어려움/확인 필요/마감/부분 빈 규칙 테스트 | **대부분 로컬 검증 완료, 부분 빈 규칙의 독립 회귀는 미흡** | 상태·마감·unknown parity는 `evaluate.test.ts`, `test_eligibility.py`에 있다. 빈 `rules`를 `needs_review`로 처리하는 구현은 `eligibility.py:L39-L47`에 있으나 이를 직접 고정하는 테스트가 확인되지 않았다. 이 테스트 커버리지 공백은 **confirmed**다. |

이 표의 원래 요구사항은 `docs/MVP_SCOPE.md:L15-L57`에 있다. 제품 기능 자체는 로컬 기준으로 대부분 충족하지만, 설계 문서가 카드 수준의 정보 표시와 오류 구분까지 요구하므로 단순히 API 응답 필드가 존재하는 것만으로 화면 완료로 판정하지 않았다.

### API·대화·AI 경계

| 요구사항 | 판정 | 근거 |
|---|---|---|
| `/api/chat` 상태 없는 게스트 조회와 confirm 전 불변 | **구현·로컬 검증 완료** | `domain/conversation.py:L1-L45`, `services/conversation.py:L194-L250`, `test_chat.py:L24-L50` |
| 허용된 단일 tool, 인용·범위·값 검증 | **구현·로컬 검증 완료** | Lambda `conversation.mjs:L8-L35`, API 검증 `conversation.py:L207-L223`, `test_chat.py:L83-L94`, `services/ai-explainer/tests/conversation.test.mjs` |
| 서버가 질문을 정하고 모델은 상태·URL·자격을 바꾸지 않음 | **구현·로컬 검증 완료** | `conversation.py:L179-L191`, `L252-L266`, `core.mjs:L28-L40`; 상태·공식 URL 회귀가 `test_ranking.py:L96-L106`과 Lambda core test에 있다. |
| 서버 생성 예시 배지·선택 시 초안만 변경 | **구현·로컬 검증 완료** | 서버 검증 `conversation.py:L114-L169`, Lambda 요청 `conversation.mjs:L39-L67`, 웹 `AppPage.tsx:L88-L94`, `AppPage.test.tsx`의 배지 테스트 |
| 예시 생성 실패와 자연어 해석 실패 구분 | **구현·로컬 검증 완료** | 생성 실패는 `_suggested_replies`의 빈 배열 `conversation.py:L114-L125`; 해석 실패 fallback은 `L207-L223`; 웹 재시도는 `AppPage.tsx:L86-L94`; API·웹 테스트가 각각 확인한다. |
| 공식 자료·규칙 기반 예시 생성 | **미구현 또는 문서 불일치** | 계약은 `docs/API.md:L76-L83`에서 관련 공식 출처 청크를 요구하지만 `_question_context`는 `conversation.py:L44-L73`에서 규칙·`officialUrl`·`sourceNote`만 구성한다. `buildSuggestionRequest`도 `conversation.mjs:L52-L56`에서 이 catalog만 전달한다. 공식 원문 청크의 ID·본문이 모델 입력에 없다. **confirmed** |
| AI 설명이 검색 실패/빈 결과를 구분 | **부분 구현, 문서 불일치** | API route는 `routes.py:L68-L73`에서 `searchStatus`를 payload에 넣지만 Lambda `core.mjs:L14-L21`의 prompt는 results와 evidence만 포함하고 `searchStatus`를 표시하지 않는다. 결과 문장은 규칙 사유와 상태로 안전하게 조립되므로 상태 왜곡은 막지만, 계약상 검색 상태를 모델에 전달한다는 요구는 충족되지 않는다. **confirmed** |
| 직접 `/api/recommend`·`/api/ai/explain` 입력의 enum·범위 엄격성 | **미구현 또는 문서 불일치** | `schemas.py:L8-L16`의 `Profile`은 `studentStatus`, `citizenship`, `housing`을 `str`로 받고 비엄격 `int` 변환을 허용한다. 실제 실행에서도 `RecommendRequest`가 `not-an-enum`, `not-a-country`, `not-a-housing`, 문자열 age를 수용했다. 반면 단계 계약의 `ConversationProfile`은 `schemas.py:L55-L64`에서 strict enum이다. `docs/API.md:L22`, `L111`의 동일한 enum·범위 경계와 일치하지 않는다. **confirmed** |
| API·crawler·domain 책임 경계 | **구현·로컬 검증 완료** | `REPOSITORY_ARCHITECTURE.md:L24-L36`, `check-structure.mjs`의 API↔crawler import 검사, 현재 `npm run verify` 구조 검사 통과 |

### 데이터·MySQL·크롤러

| 요구사항 | 판정 | 근거 |
|---|---|---|
| MySQL migration·schema version·checksum·명시적 seed | **구현, 기록된 로컬 검증 완료** | `migrations.py:L13-L48`, `database/migrations/001_init.sql:L1-L56`, `002_benefit_contract.sql:L1-L13`; `docs/progress/s3min141.md:L291-L297`에 독립 MySQL 8.4.13.1 검증이 기록되어 있다. 현재 세션에는 DB가 없어 재실행하지 못했다. |
| 규칙·URL·기간 제약과 조회 경계 검증 | **구현·기록된 로컬 검증 완료** | `002_benefit_contract.sql:L2-L13`, `mysql.py:L34-L52`, `test_mysql_integration.py`의 제약·교차 필드 테스트. 현재 테스트 실행은 DB 4건 skip이다. |
| 최신 공식 원문·청크 중복 제거·API cosine | **구현·기록된 로컬 검증 완료, RDS 미검증** | `mysql.py:L60-L107`, `test_mysql_integration.py` 검색 테스트, `docs/progress/s3min141.md:L291-L294`의 2,000 청크 로컬 측정. 실제 RDS 데이터·지연·검색 품질은 확인하지 않았다. |
| HTTPS 공식 출처 allowlist·900자 overlap chunk·hash·실행 lock·부분 실패 | **구현·crawler 로컬 검증 완료, 운영 수집 미검증** | `crawler/main.py:L36-L49`, `L60-L117`, `content.py`; crawler 테스트 6건 중 MySQL 1건은 현재 환경에서 skip. 실제 공식 사이트 수집과 timer 실행은 AWS 미검증이다. |
| 서버·crawler에 사용자 입력·비밀번호를 로그하지 않음 | **구현·정적 검토 완료** | API/Lambda의 예외·metric은 payload를 출력하지 않고, crawler 로그는 source URL과 상태만 출력한다. `services/ai-explainer/src/index.mjs:L85-L90`, `crawler/main.py:L108-L115` |

### 화면 설계 적합성

| 설계 요구 | 판정 | 근거 |
|---|---|---|
| 한글 브랜드·게스트 시작·미저장 안내 | **구현·로컬 검증 완료** | `LandingPage.tsx:L7-L16`, `AppPage.tsx:L63-L66`, HTML titles `apps/web/index.html:L6-L8`, `apps/web/app/index.html:L6-L9` |
| 390/768/1440px 배지·필터·상세 구조 | **구현·기록된 로컬 브라우저 검증 완료, 현재 세션 재실행 미검증** | 배지·패널 CSS `conversation.css:L33-L37`, `L51-L76`; 저장소 기록은 `docs/progress/s3min141.md:L291-L295`, `L308`에서 390/768/1440px E2E와 axe 0을 보고한다. 현재 환경에는 Playwright/axe와 MySQL이 없어 재현하지 못했다. |
| 결과 상태 요약·상태별 건수 | **미구현 또는 문서 불일치** | 설계는 `SCREEN_DESIGN_BRIEF.md:L65-L71`, `L135-L139`에서 상태 요약·판정별 건수를 요구한다. 실제 결과 도구는 `ConversationResults.tsx:L63-L68`에서 전체 `results.length / totalCount`만 표시하고 상태별 건수는 표시하지 않는다. **confirmed** |
| 카드의 기관·분야·접수 상태·확인일·공식 신청 행동 | **부분 구현, 문서 불일치** | 카드 마크업 `ConversationResults.tsx:L70-L73`에는 상태·기간·이름·기관·분야·사유만 있고 `verifiedAt`과 공식 링크가 없다. 날짜·공식 원문·신청 링크는 상세 패널 `L83-L90`에만 있다. V2 설계의 카드 정보 우선순위는 `SCREEN_DESIGN_BRIEF.md:L31-L35`, `L40-L42`에 있다. **confirmed** |
| 상세의 판정 근거·서류·score breakdown·확인일·원문·마감 CTA | **구현·로컬 검증 완료** | `ConversationResults.tsx:L83-L90`, `ConversationResults.test.tsx`의 상세·근거·마감 테스트 |
| 예시 배지 설명 문구와 선택 후 초점 | **부분 구현** | CSS/버튼은 `AppPage.tsx:L88-L94`, `conversation.css:L33-L37`에서 44px·수평 스크롤·초점을 제공한다. 다만 설계 문구 `docs/design/README.md:L51-L56`, `SCREEN_DESIGN_BRIEF.md:L191-L196`의 “선택 후 수정할 수 있어요” 안내와 달리 화면에는 `예시 답변`만 있다. **confirmed** |
| DB/검색/AI/오프라인 실패의 의미 구분 | **부분 구현** | 검색·AI·오프라인은 `ConversationResults.tsx:L65-L78`, `AppPage.tsx:L66-L87`에서 구분하지만 chat 503과 모델 fallback의 사용자 메시지는 구분되지 않는다. 설계 인수 기준은 `SCREEN_DESIGN_BRIEF.md:L141-L149`, `docs/design/README.md:L69-L84`다. **confirmed** |
| 키보드·dialog 복귀·reduced motion | **구현·자동 로컬 검증, 수동 범위 미완료** | 전역 focus/reduced-motion `global.css:L18-L22`, panel 복귀 `Panel.tsx:L5-L13`, 테스트 `Panel.test.tsx`; 스크린리더·실제 브라우저 포커스·200% 확대는 현재 세션에서 실행하지 않았다. |
| 과거 메시지 읽는 중 스크롤·포커스 보존 | **검증 미흡** | 설계는 `docs/design/README.md:L88-L103`, `SCREEN_DESIGN_BRIEF.md:L139`에서 위치·포커스 보존을 요구한다. `AppPage.tsx:L26`은 턴 수가 증가할 때마다 마지막 요소로 스크롤한다. 사용자가 하단을 보고 있을 때만 자동 이동하는지 현재 테스트가 없다. **likely** |

### 배포·AWS 경계

이 영역은 현재 사용자 지시상 실행하지 않았다. 코드와 문서에 필요한 설정 경계는 존재하지만 운영 완료로 표시할 수 없다.

| 항목 | 판정 | 근거 |
|---|---|---|
| API의 원격 MySQL TLS·호스트 검증 | **구현, AWS 미검증** | `mysql.py:L13-L31`, `services/api/.env.example`; 실제 RDS CA·엔드포인트·권한은 미확인 |
| Lambda·Bedrock 역할·미국 모델·Titan embedding 권한 | **구현 경계 존재, AWS 미검증** | `ai_explanation.py:L7-L21`, `embeddings.py:L7-L13`, `ai-explainer/src/index.mjs:L68-L90`; `docs/TASKS.md:L143-L145`, `L184-L192`에서 live 검증 유보 |
| S3·Amplify·API Gateway·EC2·CORS·HTTPS 공개 URL | **배포 절차만 구현, AWS 미검증** | `docs/DEPLOYMENT.md:L38-L53`, 완료 판정 `L55-L63`; 실제 URL은 저장소에 없다 |
| crawler 12시간 systemd timer | **운영 미검증** | crawler 실행 코드는 있으나 timer unit 파일은 저장소에 없다. `docs/DEPLOYMENT.md:L53`은 EC2에서 수동 설정하는 절차이고, AWS 작업 `INT-05`가 `BLOCKED`다. 이는 현재 AWS 유보 범위로 분류한다. |
| 3분 리허설·QR 새 브라우저 확인 | **AWS/공개 URL 미검증** | `docs/TASKS.md:L167-L168`, `docs/DEPLOYMENT.md:L57-L63`; 로컬 E2E 기록은 공개 URL 검증을 대신하지 않는다. |

## 문서와 현재 기준의 불일치

### `docs/SCREEN_DESIGN_BRIEF.md`

`L6`은 현재 React UI를 “최종 프론트 구현 전 참고용 프로토타입”이라고 적고, `L100`은 김도영·김누리한 구현 가능성 검토를 미완료로 표시한다. 그러나 같은 문서 `L161`, `docs/TASKS.md:L63-L73`은 DES-05 승인 완료를 기록하고, `docs/design/README.md:L119-L144`는 CHAT-01/CHAT-04 구현 완료 범위를 설명한다. 앞부분을 V2 역사 기록으로 명시하거나 현재 구현 기준 문장을 갱신해야 한다.

### `docs/TASKS.md`

현재 실행표 `L3-L13`은 단독 진행과 AWS 유보를 명확히 표현한다. 그러나 하위 역사성 표에는 다음 혼재가 남아 있다.

- `L59`의 `COLLAB-02`는 `IN_PROGRESS`이고 네 팀원의 착수를 요구하지만, 현재 단독 전환 규칙 `L173-L176`이 우선한다.
- `L141`의 BE-MS-01 완료 조건은 “동의 저장·삭제 계약 승인”을 포함하지만, 해커톤 계약 `docs/API.md:L223-L225`와 `MVP_SCOPE.md:L65-L75`는 회원·저장 기능을 폐기했다.
- `L50`은 FE-MS-01 설명에 계정 UI를 포함한 뒤 같은 문장에서 해커톤 제외를 덧붙인다. 현재 구현 기준에서는 계정 UI를 산출물로 읽지 않게 명시해야 한다.

이 항목들은 현재 사용자 화면을 직접 깨뜨리지는 않지만, 작업 완료 판정을 잘못 읽게 만드는 **confirmed 문서 불일치**다.

### `docs/progress/han-yiso.md`

현재 상단 담당 설명 `L3-L6`은 `pgvector 검색·추천순`이라고 적지만, 현재 결정과 코드·migration은 MySQL JSON 임베딩·API cosine이다(`docs/ARCHITECTURE.md:L3-L5`, `mysql.py:L1-L10`). `L10-L16`, `L36-L46`에는 12월 8일의 이전 branch·PR·PostgreSQL/RDS 계획이 남아 있고, `L48-L55`에 단독 전환 후 MySQL 기준이 추가되어 있다. 과거 기록 자체는 보존하되 상단 담당과 이전 계획을 “역사 기록”으로 표시해야 현재 인수 경계가 혼동되지 않는다.

### `docs/DEPLOYMENT.md`

이 문서는 `L1-L3`에서 실제 AWS 완료 기록이 아니라고 명시하고, `L55-L63`에서도 실제 RDS TLS·Bedrock 권한·crawl run을 확인하기 전에는 완료로 표시하지 말라고 한다. 따라서 AWS 미검증 상태 자체는 문서 불일치가 아니며, 현재 TASKS의 `BLOCKED` 상태와 일치한다.

## 검증 실행 결과

### 이번 검토 세션에서 실행한 검사

| 명령 | 결과 | 해석 |
|---|---|---|
| `git fetch --prune` | 통과; `main`과 `origin/main` 동일 | 기준 main 확인 |
| `npm run verify` | 통과; 웹 36 tests, Lambda 11 tests, lint/typecheck/structure/skills/data/build | 프론트·Lambda 로컬 계약과 정적 빌드 증거 |
| `PYTHONPATH=services/api/src:services/crawler/src .venv/bin/python -m unittest discover -s services/api/tests` | 통과; 37 tests, 4 skipped | API 단위/계약 통과. MySQL 통합 4건은 `TEST_DATABASE_URL` 미설정으로 skip |
| `PYTHONPATH=services/api/src:services/crawler/src .venv/bin/python -m unittest discover -s services/crawler/tests` | 통과; 6 tests, 1 skipped | crawler 단위/안전 테스트 통과. MySQL crawl 1건 skip |
| `python -m compileall`, `git diff --check` | 통과 | Python 문법·diff 형식 확인 |
| production preview `curl /`, `curl /app/` | 각각 HTTP 200 | 빌드된 정적 진입 파일 확인 |
| direct `RecommendRequest` 검증 실험 | 임의 enum 문자열과 문자열 age가 수용됨 | 직접 API strictness gap 재현 |

### 이번 세션에서 실행하지 못한 검사

- `TEST_DATABASE_URL`을 설정한 MySQL migration 2회, seed·snapshot 동등성, DB constraint, 실제 cosine query: **미검증**. 현재 환경에 실행 중 MySQL과 Docker가 없었다.
- `tooling/scripts/check-local-flow.cjs`: **미검증**. 현재 환경에 `playwright`와 `@axe-core/playwright`가 없고, 이 스크립트가 사용할 로컬 MySQL/API도 실행하지 않았다.
- 실제 Chrome·스크린리더·200% 확대·320px 수동 확인: **미검증**. 저장소의 과거 progress에 자동 axe/E2E 결과가 기록되어 있으나 이번 세션에서 재현하지 않았다.
- 실제 RDS·Lambda·Bedrock·API Gateway·EC2·Amplify·S3·공식 사이트 crawl·systemd timer·공개 URL·QR: **AWS 미검증**. 이는 `AGENTS.md:L24`와 `docs/TASKS.md:L144-L168`에 따른 의도된 중단이다.

저장소의 과거 로컬 증거는 `docs/progress/s3min141.md:L285-L308`에 있다. 그 기록은 독립 MySQL 8.4.13.1, API 37, crawler 6, 390/768/1440px E2E, axe 0, catalog check를 보고하지만, 실제 RDS·Bedrock·공개 URL은 검증하지 않았다고 명시한다. 이 검토에서는 그 기록을 “기록된 로컬 검증”으로 인정하되, 현재 세션에서 실행한 결과와 합치지 않았다.

## 최종 판정

**NEEDS_CHANGES.** 현재 main은 로컬 MVP 구현의 큰 줄기와 작업 경계를 갖추었고, AWS 유보 규칙도 올바르게 반영한다. 그러나 설계-구현 적합성만으로도 다음은 출시 전 해소해야 한다.

- 예시 답변 생성에 공식 원문 청크를 실제로 전달할지, 아니면 문서 계약을 규칙/sourceNote 기반으로 수정할지 결정한다.
- `/api/chat` 503을 DB 장애로 명시하고 모델 fallback·오프라인과 화면에서 구분한다.
- 결과 카드에 상태별 건수와 `verifiedAt`·공식 행동을 배치하거나 화면 명세를 명시적으로 변경한다.
- 직접 추천/설명 API의 profile 스키마를 단계 API와 같은 strict enum·범위 계약으로 통일한다.
- Lambda 설명 prompt에 `searchStatus`를 포함한다.
- Playwright/axe 검증의 설치·실행 경로를 저장소에서 재현 가능하게 만들거나, 과거 실행 환경을 별도 명시한다.
- 현재 기준 문서에서 pgvector·저장 동의·협업 진행·prototype 표현을 역사 기록으로 분리한다.

이 조치 후에도 `BE-MS-04/05`, `CHAT-02`, `INT-05`, `INT-06`은 사용자 지시가 풀릴 때까지 `AWS 미검증/BLOCKED`로 남겨야 한다. AWS 유보 상태에서 이 항목들을 완료로 바꾸거나 공개 URL·QR 완료를 주장하면 안 된다.

## 후속 상태 · 2026-12-09

이 보고서는 검토 기준 커밋 `29c28e6`의 스냅샷이며, 이후 변경을 소급해 판정하지 않는다.

- PR #20은 `85ab9c2`로 병합됐다. 단일 DDL migration 규칙과 `source_documents.raw_text`의 `MEDIUMTEXT` 확장이 추가됐고, 해당 DB 수정의 제한 계정 MySQL 8.4.13 검증은 `docs/progress/jeon-minseo.md`에 기록됐다.
- PR #23은 `8d44c67`로 병합됐다. API Dockerfile과 MySQL 8.4 컨테이너를 compose와 같은 변수·`db` 별칭으로 실행한 migration/health/recommend 확인 기록을 추가했다. `docker compose` CLI와 실제 RDS는 여전히 미검증이다.
- 문서 상태 정합성 변경은 merge commit `0bf159c`의 PR #21로 병합됐다. PR #20·#21·#23의 완료 브랜치는 삭제됐다.
- 검토 중 확인한 복지로 청년월세 3자 본문 수집 문제는 GitHub Issue #22 및 `BE-YS-06`으로 분리되어 한이소에게 READY로 배정됐다.
- `docs/SCREEN_DESIGN_BRIEF.md`, `docs/TASKS.md`, `docs/TEAM.md`, Han의 현재 진행 요약을 갱신했다. 구현 전 prototype·승인 대기와 과거 협업 상태는 이력임을 표시했다. 보고서의 문서 상태 혼재 finding은 현재 기준 문서에 한해 정리했으며, 날짜가 붙은 과거 진행 기록은 당시 사실로 보존했다.
- 팀 모드와 완료 기록은 `docs/TASKS.md`·`docs/TEAM.md`·팀원별 progress 파일을 기준으로 갱신한다. 나머지 UI/API/예시 답변·E2E 코드 finding은 개별 작업으로 배정하거나 수정하지 않았으며, 보고서의 스냅샷 기준 `NEEDS_CHANGES` 판정은 유지한다.
- 이 세션에서 `npm run verify`와 API/crawler 테스트를 다시 실행했지만 Docker가 없어 MySQL 통합 검사는 일부 skip됐다. AWS/RDS/Bedrock 라이브 검증은 하지 않았다.

## 후속 코드 변경·검증 · 2026-12-10

위 `NEEDS_CHANGES`는 검토 당시 `29c28e6` 스냅샷 판정이다. 후속 로컬 보완 상태는 다음과 같다.

| finding | 후속 상태 | 구현·검증 증거 |
|---|---|---|
| 1. 예시 답변에 공식 청크 누락 | 해결 · 로컬 | MySQL이 현재 카탈로그 URL과 일치하는 최신 성공 문서의 청크(혜택당 최대 2개·650자)를 반환한다. API가 원문 ID·본문을 Lambda에 전달하고 chunk/rule 근거 ID를 검증한다. `test_chat.py`, `test_mysql_integration.py`, Lambda `conversation.test.mjs` |
| 2. 503과 연결 오류가 같은 문구 | 해결 · 로컬 | `AppPage`에서 DB 503과 fetch/network 실패를 따로 안내한다. `AppPage.test.tsx` |
| 3. 결과 카드 정보 부족 | 해결 · 로컬 | 필터 적용 건의 세 상태별 숫자, 기관 확인일, 기간 상태에 맞는 신청/원문 링크를 제공한다. `ConversationResults.test.tsx` |
| 4. 직접 추천·설명 profile 검증 완화 | 해결 · 로컬 | enum·정수 범위·strict JSON 타입·추가 필드 금지를 적용했다. 양 endpoint의 잘못된 payload 422 검증 |
| 5. 설명 prompt의 `searchStatus` 누락 | 해결 · 로컬 | `not_requested/empty/unavailable/ok`를 명시적인 한국어 상태로 모델 prompt에 포함한다. Lambda core 테스트 |
| 6. Playwright/axe 재현 불가 | 해결 · 로컬 | exact dev dependency, Chromium 설치 단계, `test:e2e:local`과 local API 실행법을 `package.json`·`package-lock.json`·`docs/DEVELOPMENT.md`에 추가 |
| 7. 기준 문서의 오래된 상태 표현 | 해결 | 12월 9일 PR #21/#24와 후속 TASKS/progress 갱신에서 현재 기준과 역사 기록을 구분했다. 날짜별 과거 기여 기록은 보존한다 |
| 8. 대화 스크롤 위치 불확실 | 해결 · 로컬 | 하단을 따라갈 때만 자동 이동하고, 과거 위치에서는 응답을 추가해도 보존한다. 새 대화는 다시 추적한다. 컴포넌트 및 3폭 브라우저 E2E |

빈 규칙 혜택이 임의로 지원 가능이 되지 않도록 `test_eligibility.py`에 직접 회귀 검사를 추가했다. 최종 로컬 검증은 Node 25.8.2 `npm ci` 후 `npm run verify`(웹 39, Lambda 12), MySQL 8.4.13.1 API 46개, crawler 10개, catalog snapshot check, Python compileall을 통과했다. `npm run test:e2e:local`은 실제 임시 MySQL/API·결정론적 모델 대역으로 390/768/1440px에서 통과했고 axe 위반 0, 브라우저 오류 0, AWS 호출 0이었다. 사용자가 유보한 RDS·Bedrock·AWS 배포, 수동 스크린리더 검증은 여전히 미검증이다.

<details>
<summary>검토 대상 파일 맵</summary>

- 설계·범위·운영: `AGENTS.md`, `docs/MVP_SCOPE.md`, `docs/API.md`, `docs/ARCHITECTURE.md`, `docs/REPOSITORY_ARCHITECTURE.md`, `docs/SCREEN_DESIGN_BRIEF.md`, `docs/TASKS.md`, `docs/DEPLOYMENT.md`
- 인계 기록: `docs/progress/han-yiso.md`, `docs/progress/s3min141.md`
- 웹: `apps/web/src/pages/assessment/AppPage.tsx`, `ConversationResults.tsx`, `conversationModel.ts`, `apps/web/src/shared/api/client.ts`, `Panel.tsx`, `apps/web/src/styles/*`, `apps/web/src/domain/*`
- API: `services/api/src/dondream_api/api/*`, `services/api/src/dondream_api/services/*`, `services/api/src/dondream_api/domain/*`, `services/api/src/dondream_api/repositories/mysql.py`
- crawler·AI: `services/crawler/src/dondream_crawler/*`, `services/ai-explainer/src/*`
- DB·검증: `database/migrations/*`, `database/seeds/001_benefits.sql`, `services/api/tests/*`, `services/crawler/tests/*`, `services/ai-explainer/tests/*`, `tooling/scripts/check-local-flow.cjs`

전체 명령·변경 비교는 현재 작업 트리와 해당 파일을 기준으로 확인해야 한다. 이 검토는 코드 변경을 하지 않았다.

</details>
