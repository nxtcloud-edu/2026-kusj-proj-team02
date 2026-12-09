# 김도영 진행 기록

## 담당

- 프론트엔드: 랜딩, 앱 shell, 조건 입력, Cognito/게스트, 공통 반응형 기반
- GitHub: `dyoung1811` (`write` 권한 확인, `gh auth status`로 계정 일치 확인)

## 현재 작업 · 2026-12-08

- 이름 · 작업 ID: 김도영 · FE-DY-01 (선구현 공통 UI·입력 접근성 검수와 보완)
- 실제 브랜치: `feat/fe-dy-01-ui-shell`
- 작업 유형: 기능(선구현 검수·보완). 화면을 새로 만들지 않는다.
- 상태: IN_PROGRESS (브랜치 푸시 후 PR 대기. PR을 열면 REVIEW)
- 기준: [작업표](../TASKS.md) · [화면 설계](../SCREEN_DESIGN_BRIEF.md) · [디자인 팩](../design/README.md) · [개발 환경](../DEVELOPMENT.md)

### 완료 조건

- 390·768·1440px와 320px·200% 확대에서 가로 넘침·잘림 없음, 조작 요소 44px 이상.
- 키보드만으로 입력 전송, 모달 열기·닫기, 초점 복귀가 가능하고 새 답변이 보조기기에 알려진다.
- `npm run verify` 통과. 변경 전후를 같은 실제 브라우저 스크립트로 측정해 비교한다.
- 첫 PR을 `main`에 제출한다(변경 범위·검증 결과·담당 경로 밖 변경 이유 포함).

### 통합 이력 (원격 변경과 충돌 방지)

- 작업 중 `origin/main`이 f6ef06e → 2b6eb8a로 전진했다(CHAT-04 예시 배지, FE-NH-01 등 27커밋).
- 병합 시뮬레이션(`git merge-tree`)에서 `AppPage.tsx`·`conversation.css`·`conversationModel.test.ts` 충돌을 확인했다. 내 브랜치에는 커밋이 없었으므로 변경을 stash로 보존하고 `git merge --ff-only origin/main`으로 최신 main에 올린 뒤, 최신 코드를 다시 측정해 유효한 수정만 재적용했다.
- CHAT-04가 숫자 직접 입력 폼과 `선택형으로 계속` 버튼을 제거해 결함 1(숫자 입력 칸 사용 불가)은 소멸했다. 이를 위한 수정(`numericRange`, 힌트, `manual-form` CSS)은 폐기했다.

### 최신 main 기준 실측과 결과 (프로덕션 빌드, Chromium 159, 모의 API)

| 결함 | 수정 전(main 2b6eb8a) | 수정 후 |
|---|---|---|
| 입력창 글자 | 15px | 16px |
| 44px 미만 조작 요소 | 브랜드 링크 63×34, 계정 화면 84×34 | 0건(모든 폭) |
| 계정 모달 첫 포커스 | 홈 링크(Enter 시 앱 이탈) 또는 스크롤 영역(320·720px) | 제목 `h1`, 설계의 파란 3px 링 |
| Enter 전송 후 포커스 | `BODY`로 빠지고 복귀 없음, 이후 키 입력 유실 | 입력창 유지, 이후 키 입력 정상 |
| 새 질문 도착 안내 | live region 없음 | 숨은 `role="status"`에 질문·결과 요약 |
| 필터 칩 선택 상태 | 연한 배경 하나(흰색 대비 1.12:1) | 파란 테두리·파란 글자(대비 4.95:1·5.57:1) |

변경 없이 정상 확인: 가로 넘침 0, 페이지 오류 0, axe(wcag2a/aa·21·22aa·best-practice) 위반 0(390·768·1440px), 상세·필터·계정 dialog Esc 닫힘과 열기 버튼 복귀, Tab 순서, 3px 포커스 링, 예시 배지(CHAT-04) 44px·줄 내부 가로 스크롤·선택 시 초안 채움·입력창 포커스.

### 변경 파일

- `apps/web/src/styles/global.css`: `.sr-only`, 포커스 링을 `[tabindex="-1"]`에도 적용.
- `apps/web/src/styles/conversation.css`: 입력창 16px, 브랜드 링크 44px, 선택 칩 상태.
- `apps/web/src/shared/ui/Panel.tsx`, `shared/auth/AccountView.tsx`: 계정 모달 첫 포커스를 제목으로.
- `apps/web/src/pages/assessment/AppPage.tsx` (담당 경로 밖, 통합 책임 김누리한): 입력창 `disabled`→`readOnly`, 상태 알림 `<p role="status">` 1개와 파생 문자열. CHAT-04의 `composerInput` ref·예시 배지 코드는 건드리지 않았다.
- 테스트 추가: `AppPageInput.test.tsx`(2), `shared/ui/Panel.test.tsx`(1).

### 검증

- 새 테스트는 구현 전 의도한 이유로 실패(disabled 입력창, 알림 영역 없음, 포커스 없음)했고 구현 후 통과.
- `npm run verify` 통과: lint, typecheck, 구조·스킬·데이터 검사, Web 28건, Lambda 10건, build. `git diff --check` 통과.
- 실제 브라우저: `/tmp/dondream-fe-dy-01-check`의 `check.cjs`로 390·768·1440px와 320px·200%(720px) 수정 전후 측정. 캡처 `shots/{before,main-latest,final}/`는 저장소에 올리지 않았다.

### 미검증·남은 위험

- 스크린리더(NVDA·VoiceOver) 실청취 미검증. 알림 영역은 DOM·테스트로만 확인했다.
- 실제 iOS Safari 확대 동작은 미검증(글자 16px 적용만 확인).
- 계정 화면에서 `저장 동의 보기` 클릭 뒤 포커스가 사라지는 문제는 측정하지 않아 미수정.
- 마우스·터치로 `보내기`를 누르면 버튼이 `disabled`가 되어 포커스가 사라진다(Enter 경로만 수정).
- 입력창 테두리(`--line`)는 흰색 대비 1.28:1로 비텍스트 3:1에 미달하나 승인된 시안 값이라 변경하지 않았다. 디자인 결정 필요.
- `AppPage.tsx` 변경은 김누리한·김민세 확인 후 병합한다.

## 재개 지점

- Git: `feat/fe-dy-01-ui-shell`, origin/main 2b6eb8a 위에 FE-DY-01 커밋. stash `fe-dy-01: 병합 전 보존`에는 폐기한 숫자 입력 수정이 남아 있다(필요 없으면 `git stash drop`).
- 다음 명령: `git fetch origin && git status -sb`, PR 열기 후 상태를 REVIEW로 변경.
- 다음 작업: FE-DY-02(소개 페이지 최종 검수) 또는 FE-DY-03(실서버 대화 입력 검수) 중 작업 선택 규칙 3번으로 선택.
- 브라우저 검증 재실행: `cd /tmp/dondream-fe-dy-01-check && LD_LIBRARY_PATH=$PWD/root/usr/lib64 node check.cjs <라벨> && node summarize.cjs <라벨>` (preview 서버: `npm run preview --workspace @dondream/web -- --host 127.0.0.1`).
