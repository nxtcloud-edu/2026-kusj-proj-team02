# 김누리한 진행 기록

## 담당

- 프론트엔드: 결과 카드, 정렬·필터, 혜택 상세·공식 근거, AI 설명과 결과 상태
- GitHub: `HanTul` (`write` 권한 확인)

## 12월 8일 시작 작업

- 배정 상태: BLOCKED (2026-12-08) · 김누리한(`HanTul`) · FE-NH-04 · 브랜치 `feat/fe-nh-04-ai-states` (`origin/main` 44b2e70 기준)
- 작업: FE-NH-04 · AI 설명 성공·로딩·실패·오프라인을 구분하고, 설명 오류에도 기존 판정·공식 링크를 보존하는지 검수·보완
- 브랜치: `feat/fe-nh-04-ai-states`
- 검증: AI 설명 상태 UI 테스트, Chromium 390/768/1440px, 제공 DB 읽기 전용 연결·실제 API 오류 경계 확인
- 차단: DB host는 private IP `172.31.0.133`으로 해석되지만 5432 TCP와 read-only 연결이 timeout. 실제 Lambda 이름·권한도 없어 Lambda/Bedrock 성공·지연은 호출하지 못함. RDS 보안 그룹/VPC 경로와 AI Lambda 실행 구성이 필요.
- 배정 상태: IN_PROGRESS (2026-12-08) · 김누리한(`HanTul`) · FE-NH-02 · 브랜치 `feat/fe-nh-02-filters` (`origin/main` 2b6eb8a 기준)
- 작업: FE-NH-02 · 결과 메시지별 정렬·4개 필터·조합·건수·active chip·전체 초기화와 상태 보존 계약 대조·보완
- 브랜치: `feat/fe-nh-02-filters`
- 검증: filter/sort UI 테스트, 결과별 상태 복귀, Chromium 390/768/1440px
- 시작 전: 김민세 선구현 브랜치 `feat/figma-frontend-preimplementation`의 main 통합 여부를 확인한다. 기존 화면 재구현 대신 검수·보완한다.
- 시작: [팀 시작표](../TEAM.md#12월-8일-시작표)의 절차대로 최신 main에서 브랜치를 연 뒤 이 기록에 본인 이름·작업 ID·실제 브랜치를 남긴다.
- 기준: [작업표](../TASKS.md), [개발 환경](../DEVELOPMENT.md), [API와 대화 예시](../API.md#프론트-인계용-대화-예시)

### 2026-12-08 · FE-NH-01 진행 (작업 유형: 기능 검수·보완)

- 목표·완료 조건: `ConversationResults`를 계약 fixture(`services/api/tests/fixtures/conversation-contract.json`)와 대조해 세 상태·점수·서류·링크·근거와 두 결과 메시지의 상세 복귀를 검수하고 보완 PR을 제출한다.
- 사전 확인: 선구현(`feat/figma-frontend-preimplementation`)의 `apps/web`은 이미 main에 통합됨(PR #7). 기준선 `npm run verify` 통과(Web 16·Lambda 6).
- 완료한 단위 1 · 계약 대조 테스트: `ConversationResults.test.tsx` 6건 추가. fixture의 4건(지원 가능 1·확인 필요 2·지원 어려움 1)을 그대로 사용한다. 상태 순서·건수, 확인 필요 사유(manualChecks)·서류·점수·확인일·공식 링크, 선택한 혜택 근거만 중복 없이 표시, 접수 종료 공고의 신청 링크 숨김, 두 응답의 필터 독립과 상세 복귀를 확인한다.
- 발견한 문제 2건(수정 전 테스트 실패 확인 후 수정):
  1. 지원 어려움 카드가 실제 탈락 사유(`현재 공고의 신청 기간 종료`) 대신 첫 `pending` 사유(`부모와 별도 월세 거주 정보 확인 필요`)를 표시. 승인 시안(`docs/design/images/components/result-content.png`)은 마감 사유를 보여준다. 탈락 사유 → 확인 필요 항목 → 혜택 설명 순으로 요약하도록 수정.
  2. 클릭해도 버튼에 포커스를 주지 않는 브라우저(Safari 등)에서 상세·필터 패널을 닫으면 포커스가 `body`로 떨어짐(`Panel`이 열 때의 `document.activeElement`를 복원하므로). 카드·필터 버튼을 열기 직전에 포커스를 주도록 `ConversationResults`에서 처리. `Panel`(김도영 담당 `shared/ui`)은 수정하지 않았다.
- 변경 파일: `apps/web/src/pages/assessment/ConversationResults.tsx`, `apps/web/src/pages/assessment/ConversationResults.test.tsx`(신규), `docs/TASKS.md`(FE-NH-01 IN_PROGRESS), 이 기록.
- 검증(실행함): `npx vitest run src/pages/assessment/ConversationResults.test.tsx` 수정 전 4 통과·2 실패 → 수정 후 6 통과. `npm run verify` exit 0(lint·typecheck·구조·스킬·데이터 검사, Web 22건, Lambda 6건, build). `git diff --check` 통과.
- 개발 환경 설치(2026-12-08, 사용자 승인): Amazon Linux 2023에 `dnf`로 Chromium 실행 라이브러리(nss, atk, mesa-libgbm, alsa-lib, libxkbcommon, pango 등)와 `google-noto-sans-cjk-kr-fonts`. 저장소 `.venv`(gitignore)에 API·크롤러 requirements. 저장소 밖 `~/tools/browser-check`에 Playwright Chromium(저장소 `package.json`·lock 변경 없음). Docker·PostgreSQL 서버는 이번 작업에 불필요해 설치하지 않음.
- 검증(실행함, 실제 브라우저): `~/tools/browser-check/check.cjs`(저장소 밖)로 `npm run preview`한 `/app/`을 Chromium에서 390/768/1440px 각각 실행, 51/51 통과. 오프라인 시연 데이터로 질문 3개에 답해 결과 4건에 도달. 상태 순서(지원 가능→확인 필요 2→지원 어려움), 마감 카드의 `현재 공고의 신청 기간 종료`와 `접수 마감`, 마감 상세에 신청 링크 없음·기관 원문 링크 있음, 확인 필요 상세의 수동 확인 사유·신청 링크, 상세 닫기(버튼·Escape) 후 같은 카드 포커스, 상세 복귀 후 `.conversation-history` scrollTop 동일, 교통 필터 1건·활성 칩·칩 해제 4건, 페이지 가로 넘침 0, 콘솔·페이지 오류 0. 캡처 `/tmp/nurihan-evidence/{390,768,1440}-{results,detail-closed,detail-review,filter,filtered}.png` 중 390 결과·390 확인 필요 상세·1440 결과를 육안 확인(한글 글꼴 정상, 겹침·잘림 없음). 첫 실행의 Escape 포커스 3건 실패는 스크립트가 텍스트를 30자만 비교한 오탐이었고 수정 후 재실행해 통과.
- 검증(실행함, 서버 계약): `.venv`로 API 27건(DB 통합 3건 skip)·크롤러 2건 통과. `tests.test_api_contract`가 `conversation-contract.json`을 FastAPI 코드로 게스트·로그인 사용자 모두 재생해 통과 → fixture는 실제 서버 응답 형태. `tests.test_chat` 8건 통과.
- 미검증: ① RDS·pgvector에 연결한 실제 API 응답(DB 서버 없음; fixture·서버 재생까지만) ② 실제 Safari·모바일 기기(Chromium에서만 확인; 포커스는 jsdom 테스트로 "클릭해도 포커스 없음" 조건 재현) ③ 스크린리더 ④ 서버 연결(`apiBaseUrl`) 모드의 화면 흐름(이번 브라우저 확인은 오프라인 시연 모드) ⑤ 768px 캡처의 육안 확인(자동 확인은 통과).
- FE-NH-03 후보(이번 범위 밖): 근거의 수집일이 `2026-12-07T01:00:00Z` 원문 그대로 표시됨.
- 현재 Git 상태: 브랜치 `feat/fe-nh-01-result-cards`, 커밋 `9c8f080`(작성자 `HanTul`)을 `origin/feat/fe-nh-01-result-cards`에 push함. `origin/main`(`f6ef06e`) 대비 충돌 없음(`git merge-tree`로 `feat/be-ms-03-bedrock-controls`·`feat/collab-02-team-start`와도 확인). PR 대상은 현재 개발 저장소인 `origin`(`what-is-team-name/minse-tv`)의 `main`으로 확정(사용자 확인, 2026-12-08; README의 `nxtcloud-edu/2026-kusj-proj-team02`는 이전 예정 기준 저장소). PR은 아직 열지 않음.
- 인증: 이 서버 code-server의 `GIT_ASKPASS`가 `HanTul`(GitHub ID 150041766) 계정 자격을 제공해 HTTPS push가 동작함. 별도 SSH 키·토큰은 만들지 않았다. 커밋 정보는 이 저장소 로컬 설정(`user.name=HanTul`, 이메일은 본인 GitHub 계정 이메일)이며 전역 설정은 바꾸지 않았다.
- 재개 지점: PR #9가 `main`에 병합되었고 CI verify·terraform이 통과했다. FE-NH-01은 `REVIEW`로 전환했으며, 다음 후보는 FE-NH-04다. 실 RDS·pgvector·Safari·스크린리더·실서버 화면 흐름은 후속 검증 범위다.

### 2026-12-08 · FE-NH-04 진행 (작업 유형: 기능 검수·보완)

- 목표·완료 조건: AI 설명의 성공·로딩·Lambda 실패·DB 실패·오프라인을 구분한다. 설명 상태가 기존 결과의 판정, 카드, 공식 링크를 바꾸지 않으며, 390/768/1440px에서 가로 넘침·콘솔 오류 없이 동작하는지 확인한다.
- 영향 경계: `ConversationResults.tsx`가 `/api/ai/explain` 계약을 소비한다. 상태·공식 URL은 서버 규칙 결과가 소유하며 AI 설명은 바꾸지 않는다. 공통 `Panel`, API 계약, DB 스키마는 수정하지 않았다.
- 완료한 단위 1 · 테스트 우선: `ConversationResults.ai.test.tsx` 4건을 추가했다. 수정 전 로딩 안내·502·503·오프라인 구분 요구가 모두 실패하는 것을 확인한 뒤 구현했다. 현재는 로딩 중 중복 요청 차단·live status, 성공 후 카드 유지, Lambda 502의 규칙/링크 유지 안내와 재시도, DB 503의 별도 안내, 오프라인 요청 0건을 검증한다.
- 완료한 단위 2 · UI 보완: `ExplanationState`로 idle/loading/success/offline/error를 명시한다. 502는 “쉬운 설명을 불러오지 못했어요”, 503은 “추천 데이터를 다시 확인할 수 없어요”로 구분한다. 실패·오프라인은 Figma 오류 상태처럼 정보 패널로 안내하되, 기존 카드·규칙 사유·기관 링크를 그대로 남긴다.
- DB·실제 API 경계: 제공된 DB host는 사설 IP `172.31.0.133`으로 해석됐고 포트 5432 TCP와 읽기 전용 psycopg 연결이 timeout이었다. DB에 쓰기·마이그레이션은 하지 않았다. 임시 환경 변수로 로컬 FastAPI를 실행하면 `/health`는 200이고 `/api/recommend`·`/api/ai/explain`은 계약대로 503 `benefit database unavailable`을 반환했다. `http://127.0.0.1:4173` 검증 origin을 허용한 뒤 브라우저에서도 DB 503 상태를 확인했다. RDS 보안 그룹/VPC 경로가 열리고 Lambda 이름·권한이 준비되기 전까지 실 Lambda 성공·지연은 미검증이다.
- 브라우저 검증: 저장소 밖 `~/tools/browser-check/check-ai-states.cjs`로 실제 production build와 Playwright Chromium을 사용했다. 390/768/1440px에서 계약 모의 200 성공·350ms 로딩·502 Lambda 실패·오프라인을 각각 확인하고, 390px에서 위 로컬 FastAPI DB 503까지 확인해 13/13 통과했다. 카드 수·판정 보존, 재시도 문구, 가로 넘침·콘솔 오류 0을 검사했다. 캡처는 `/tmp/nurihan-evidence/{390,768,1440}-ai-{success,502,offline}.png`, `390-ai-503-db.png`에 있다.
- 최신 원격 반영: CHAT-04가 AppPage·types·CSS를 바꾼 `origin/main` 44b2e70을 fetch해 로컬 `main`만 fast-forward했다. 이전 작업 브랜치에 main을 병합하지 않고, 코드 커밋 `cc2cb47`을 최신 기준의 새 `feat/fe-nh-04-ai-states`로 cherry-pick해 `d996676`으로 적용했다. 현재 새 예시 답변 UI와 AI 설명 상태 UI가 함께 존재한다.
- 현재 검증: 최신 CHAT-04 기준에서 `npm run verify` exit 0(Web 27·Lambda 10), API 29(DB 통합 3 skip), crawler 2, `git diff --check` 통과.
- 미검증·남은 위험: ① 실제 RDS·pgvector 카탈로그와 Lambda/Bedrock 성공·지연 ② Safari·실기기·스크린리더 ③ 실 배포 URL ④ 최신 CHAT-04 기준 전체 회귀 검증과 PR. 이 조건이 해소되기 전 FE-NH-04를 REVIEW/DONE으로 바꾸지 않는다.
- 재개 지점: Draft PR #17(`https://github.com/what-is-team-name/minse-tv/pull/17`, base `main`, CI `verify`·`terraform` 성공, 리뷰어 `s3min141` 요청)을 열었다. RDS 보안 그룹/VPC 경로와 AI Lambda 이름·권한이 준비되면 Draft를 해제하기 전에 실제 Lambda 성공·지연을 확인한다. 현재 다른 담당 작업은 모두 선행 조건이 BLOCKED/REVIEW여서 시작하지 않는다. 원격 점검은 작업 시작/단위 완료/push·PR 직전에 `~/tools/sync-check.sh`를 실행하고, 로컬 `main`만 fast-forward한다. 현재 브랜치에는 main을 병합하지 않는다.
### 2026-12-08 · FE-NH-02 진행 (작업 유형: 기능 검수·보완)

- 목표·완료 조건: 서버 응답의 sort·filters를 화면에 반영하고, 결과 메시지별로 정렬 3개·필터 4개·조합·건수·active chip·전체 초기화를 제공한다. 필터 상태는 해당 응답 컴포넌트에만 남겨 다른 결과 메시지와 섞이지 않게 한다.
- 계약·설계 대조: API 계약은 sort `recommended`/`deadline`/`verified`, filters `status`/`category`/`periodState`/`provider`의 AND 조합을 정의한다. 화면 필터는 그 응답의 UI 상태만 바꾸고 자연어 필터는 새 서버 응답을 만든다. 프로필·발화는 URL에 넣지 않는 설계를 유지했다.
- 발견·보완: 기존 UI가 `response.sort`만 초기값으로 쓰고 `response.filters`를 무시해 서버가 적용한 조건의 chip·건수가 화면에 반영되지 않았다. `responseOptions`로 다섯 옵션을 초기화하고 활성 조건이 있을 때 결과 도구막대에 전체 초기화를 추가했다. 전체 초기화는 현재 응답의 로컬 옵션만 기본값으로 되돌린다.
- 테스트 우선: `ConversationResults.filters.test.tsx` 3건을 추가했다. 수정 전 서버 category filter가 4건으로 보이고 전체 초기화 버튼이 없어 2건이 의도대로 실패했다. 수정 후 서버 filter/sort 반영, 네 필터와 정렬 조합, 독립적 전체 초기화, 세 정렬 선택지를 통과한다.
- 검증(실행함): `npm run verify` exit 0(Web 28·Lambda 10), API 31(DB 통합 3 skip), crawler 2, `git diff --check` 통과. `~/tools/browser-check/check-filters.cjs`에서 최신 `/api/chat` 결과 계약을 모의해 production build를 Chromium 390/768/1440px에서 검수했다. 네 필터·마감 임박순 조합 1건, active chip 5개, 전체 초기화 4건, 가로 넘침·페이지 오류 0으로 33/33 통과.
- 현재 Git: `feat/fe-nh-02-filters` 로컬 작업. 다른 팀원 브랜치를 이 브랜치에 병합하지 않았다. FE-NH-04 Draft PR #17과 같은 `ConversationResults` 파일을 다루므로 push·PR 직전에 main 대비 merge-tree로 충돌 여부를 확인한다.
- 재개 지점: PR #18(`https://github.com/what-is-team-name/minse-tv/pull/18`, base `main`)을 열었고 CI `verify`·`terraform`이 성공했다. 리뷰어 `s3min141` 요청 완료. 작업표의 FE-NH-02를 `REVIEW`로 전환했으며, 사용자 지시에 따라 다음 작업은 시작하지 않는다.

### 12월 7일 승인 전 기록 (현재 배정을 대체하지 않는 과거 기록)

- 최종 UI 구현은 DES-05 화면 설계 승인까지 대기
- ALG-05 정렬·필터 API 계약 검토 준비

#### 선행 완료 후 시작

1. FE-NH-01 결과 목록·상태 카드
2. FE-NH-02 조건별 정렬·필터
3. FE-NH-03 혜택 상세·근거
4. FE-NH-04 AI 설명·오류 상태
5. FE-NH-05 결과·필터 테스트

#### 막힌 점

- DES-05와 ALG-05 미완료

### 2026-12-09 통합 인계
- 김민세 단독 작업 전환으로 FE-NH-01 기록 브랜치와 PR17/18을 함께 통합한다. PR12의 과거 REVIEW 전환이 더 최근의 구현·검증 내용을 덮어쓰지 않도록 현재 기록을 보존했다. 위 PostgreSQL/인증·AWS 대기는 과거 환경 이력이다. 현재 MySQL/게스트·AWS 테스트 유보 기준은 TASKS.md를 따른다.
