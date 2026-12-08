# 김누리한 진행 기록

## 담당

- 프론트엔드: 결과 카드, 정렬·필터, 혜택 상세·공식 근거, AI 설명과 결과 상태
- GitHub: `HanTul` (`write` 권한 확인)

## 12월 8일 시작 작업

- 배정 상태: IN_PROGRESS (2026-12-08 착수) · 김누리한(`HanTul`) · FE-NH-01 · 브랜치 `feat/fe-nh-01-result-cards` (`origin/main` f6ef06e 기준)
- 작업: FE-NH-01 · 선구현 결과·필터·상세를 fixture/실 API와 대조하고 보완. AppPage 통합 담당
- 브랜치: `feat/fe-nh-01-result-cards`
- 검증: 세 상태·서류·마감·기관 링크를 확인하고 결과 UI 테스트 실행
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
- 검증(실행함, 실제 브라우저, 두 결과 메시지): `~/tools/browser-check/check-two.cjs`(저장소 밖)로 오프라인 시연 모드의 `/app/`에서 결과 메시지 2개를 만들고 390/768/1440px 각각 실행, 45/45 통과. 첫 응답에 교통·둘째 응답에 주거 필터를 따로 적용해 건수·활성 칩이 서로 독립, 둘째 응답의 청년월세 상세(신청 링크 없음)를 버튼으로 닫으면 둘째 응답의 같은 카드에 포커스·scrollTop 동일, 첫 응답의 K-패스 상세(공식 신청 링크 있음)를 Escape로 닫으면 첫 응답의 같은 카드에 포커스·scrollTop 동일, 닫은 뒤에도 두 필터 유지, 한쪽 필터만 해제해도 다른 쪽 유지, 가로 넘침 0, 콘솔·페이지 오류 0. 이전의 한 메시지 51/51 확인과 합쳐 FE-NH-01 완료 기준의 "두 메시지 상세 복귀"를 실제 브라우저로 확인했다.
- 미검증: ① RDS·pgvector에 연결한 실제 API 응답(DB 서버 없음; fixture·서버 재생까지만) ② 실제 Safari·모바일 기기(Chromium에서만 확인; 포커스는 jsdom 테스트로 "클릭해도 포커스 없음" 조건 재현) ③ 스크린리더 ④ 서버 연결(`apiBaseUrl`) 모드의 화면 흐름(이번 브라우저 확인은 오프라인 시연 모드) ⑤ 768px 캡처의 육안 확인(자동 확인은 통과).
- FE-NH-03 후보(이번 범위 밖): 근거의 수집일이 `2026-12-07T01:00:00Z` 원문 그대로 표시됨.
- 현재 Git 상태(2026-12-08 갱신): 코드 커밋 `9c8f080`·진행 기록 커밋 `c92a2d8`(작성자 `HanTul`)은 김민세가 `fad848a`(`[FE-NH-01] 결과 카드·상세 복귀 검수 및 보완`)로 `origin/main`에 통합했다. 내 브랜치 `feat/fe-nh-01-result-cards`의 코드(`apps`·`services`·`tooling` 등)는 `origin/main`과 동일하며 문서·에이전트 파일만 다르다. 이 브랜치의 로컬 커밋 `5ee95dc`(진행 기록 본문의 개인 이메일 제거)는 아직 push하지 않았다. 이미 `main`에 있는 `c92a2d8`의 해당 줄에는 이메일이 남아 있다. `main`을 이 브랜치에 병합하지 않는다(사용자 지시). 별도 PR은 열지 않았고 `origin/main`의 `docs/TASKS.md`에서 FE-NH-01은 `IN_PROGRESS`다.
- 인증: 이 서버 code-server의 `GIT_ASKPASS`가 `HanTul`(GitHub ID 150041766) 계정 자격을 제공해 HTTPS push가 동작함. 별도 SSH 키·토큰은 만들지 않았다. 커밋 정보는 이 저장소 로컬 설정(`user.name=HanTul`, 이메일은 본인 GitHub 계정 이메일)이며 전역 설정은 바꾸지 않았다.
- 남은 FE-NH-01 완료 조건: ① 실제 RDS·pgvector 응답 대조(DB 서버가 없어 미검증) ② 김민세 검토 후 DONE 전환. PR #12(`https://github.com/what-is-team-name/minse-tv/pull/12`, base `main`, 리뷰어 `s3min141`)를 제출했고 CI `verify`·`terraform`이 성공했다(2026-12-08). 이에 따라 `docs/TASKS.md`의 FE-NH-01을 `REVIEW`로 바꿨다. 코드 변경은 `fad848a`로 이미 main에 통합되어 있으며 PR #12는 진행 기록만 포함한다. 다음 작업은 작업 선택 규칙 3번에 따라 READY인 FE-NH-04다. FE-NH-02·03은 선행인 FE-NH-01이 DONE이 될 때까지 BLOCKED. 명령: `~/tools/sync-check.sh`(읽기 전용 원격 점검) → `git status --short --branch` → `npm run verify`. 화면 재확인: `npm run build && npm run preview --workspace @dondream/web -- --host 127.0.0.1 --port 4173` 후 `node ~/tools/browser-check/check.cjs`, `check-two.cjs`.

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
