# Team

12월 8일 팀 병렬 작업부터 최신 `main`을 기준으로 개인 작업 브랜치와 PR을 사용한다. 아래 표는 작업 소유권이다.

| member_id | 이름 | GitHub (저장소 권한) | 주 담당 | 담당 경로 | 현재 작업 |
|---|---|---|---|---|---|
| s3min141 | 김민세 | `s3min141` (admin) | 설계·PM + 백엔드 | `docs/`, `services/api/src/dondream_api/{api,core,main.py}`, `services/ai-explainer/`, `infrastructure/` | COLLAB-02 착수 확인·선구현 PR 통합 |
| kim-doyoung | 김도영 | `dyoung1811` (write) | 프론트엔드 — 랜딩·입력·인증 | `apps/web/src/pages/landing/`, `apps/web/src/pages/assessment/conversationModel.ts`, `apps/web/src/shared/{ui,auth}/`, `apps/web/src/styles/` | FE-DY-01 공통 UI·대화 셸 |
| jeon-minseo | 전민서 | `minseo204` (write) | 데이터베이스 구현 | `database/`, `services/api/src/dondream_api/{repositories,migrations.py}`, DB 통합 테스트 | DB 계약·마이그레이션 점검 |
| kim-nurihan | 김누리한 | `HanTul` (write) | 프론트엔드 — 결과·정렬·필터 | `apps/web/src/pages/assessment/{AppPage,ConversationResults}.tsx`, `apps/web/src/domain/`, 결과 UI 테스트 | FE-NH-01 결과 목록·상태 카드 |
| han-yiso | 한이소 | `nobletem` (admin) | 백엔드 — 추천·크롤링·검색 | `services/api/src/dondream_api/{domain,services}/`, `services/crawler/`, 추천 테스트 | BE-YS-03 자격 판정 경계 검증 |

## 프론트 선구현 진행 안내

김민세가 `feat/figma-frontend-preimplementation`에서 Figma 대화·결과·필터·상세·계정 UI와 간결한 소개 페이지를 선구현했다. 로컬 검증은 완료했으며 아직 main 통합 전이다. 먼저 PR로 main에 통합한 뒤 아래 브랜치를 만든다. 프론트 두 명의 첫 작업은 기존 구현의 검수·보완이며, 같은 화면을 새로 만들지 않는다. 실 인증·프로필 저장·Bedrock은 각 후속 계약에서 검증한다.

## 12월 8일 시작표

각자 이름을 눌러 진행 기록을 열고, 첫 작업 하나로 시작한다. 공통 기준은 [작업표](TASKS.md), [승인된 Figma](https://www.figma.com/design/0Rn727TJHKxcOMELICz9gQ), [API 계약](API.md), [자연어 대화 fixture](../services/api/tests/fixtures/chat-contract.json)다.

| 진행 기록 | 첫 작업 | 작업 브랜치 | 첫 결과물 |
|---|---|---|---|
| [김도영](progress/kim-doyoung.md) | FE-DY-01 | `feat/fe-dy-01-ui-shell` | 선구현 셸·버튼·입력의 키보드·모바일 접근성을 검수하고 보완 PR 제출 |
| [김누리한](progress/kim-nurihan.md) | FE-NH-01 | `feat/fe-nh-01-result-cards` | 선구현 결과·필터·상세를 fixture/실 API와 대조하고 보완 PR 제출. AppPage 통합 담당 |
| [전민서](progress/jeon-minseo.md) | DB-01 | `feat/db-01-migrations` | 빈 로컬 DB부터 마이그레이션 순서·버전·재실행·롤백 원칙 확정 |
| [한이소](progress/han-yiso.md) | BE-YS-03 | `feat/be-ys-03-eligibility` | 기존 판정 엔진과 오프라인 판정의 경계 비교. unknown·수동 심사·기간·탈락 이유 검증 |

1. 로컬 변경은 먼저 확인·보존한다. 깨끗한 작업 트리에서 `git fetch origin` 후 `git switch -c <표의 브랜치> origin/main`으로 시작한다. 이미 생성한 브랜치는 `git switch <브랜치>`로 재개한다.
2. 각자 진행 기록에 **이름 · 작업 ID · 실제 브랜치**를 남기고 해당 작업을 IN_PROGRESS로 바꾼다. 첫 PR은 main을 대상으로 열고 변경 범위와 검증 결과를 적는다. 공통 계약 변경은 소비자와 김민세가 함께 검토한다.
3. 김민세는 네 사람의 기록 또는 회의 중 직접 확인한 결과를 대조한다. 네 명 모두 자신의 작업과 브랜치를 확인하면 COLLAB-02를 DONE으로 바꾼다.

### COLLAB-02 현재 착수 기준

- 현재 기준 브랜치는 `main`의 `f6ef06e`이며 `origin/main`과 동일하다.
- `apps/`와 `services/`의 선구현 코드는 현재 `main`에 이미 들어와 있다. 원격 `feat/figma-frontend-preimplementation`은 현재 `main`과 앱·서비스 코드가 같고, 이전 문서·디자인 팩을 가리키는 오래된 브랜치다. 이 브랜치를 다시 병합하지 않는다.
- 기준선 검증은 `npm ci && npm run verify`, API 27건(통합 DB 3건 skip), crawler 2건으로 통과했다. `npm ci`에서 현재 Node 22.21.1과 jsdom 엔진 범위 차이 경고가 있었으므로 팀 환경은 지원 LTS를 사용한다.
- 각 팀원은 최신 `main`에서 아래 명령으로 자신의 브랜치를 만들고, 실제 브랜치와 작업 ID를 progress 파일에 기록한다.

```bash
git fetch --prune origin
git switch -c <작업표의-브랜치> origin/main
git status --short --branch
```

- 김도영은 `FE-DY-01`, 김누리한은 `FE-NH-01`, 전민서는 `DB-01`, 한이소는 `BE-YS-03`을 시작한다. 김민세는 네 원격 브랜치와 네 progress 기록을 대조한 뒤에만 `COLLAB-02`를 `DONE`으로 바꾼다.

## 협업 경계

- 김민세가 DES-05를 승인했다. 김도영·김누리한은 작업표의 READY 항목부터 시작한다. 김민세 선구현을 기반으로 담당 영역을 검수·보완한다.
- 김민세는 API 요청·응답과 오류 계약을 소유하고, 한이소는 그 계약 안에서 추천·크롤링 서비스를 구현한다.
- 전민서는 DB 스키마와 쿼리 성능을 소유한다. 테이블·인덱스 변경은 한이소와 영향 검토 후 진행한다.
- `apps/web/src/pages/assessment/AppPage.tsx` 통합 책임자는 김누리한이며, 김도영은 conversationModel·인증 모듈과 공통 컴포넌트를 별도 파일로 제공한다.
- 공통 계약 변경은 관련 담당자와 김민세의 검토 후 병합한다.

## 인수인계 계약

| 제공자 → 소비자 | 계약 |
|---|---|
| 김민세 → 프론트 2명 | 승인된 화면 명세, 디자인 토큰, API/OpenAPI 계약 |
| 전민서 → 한이소 | 마이그레이션, pgvector 검색 SQL, 트랜잭션·제약 조건 |
| 한이소 → 김민세·프론트 | `status`, `recommendationScore`, `scoreBreakdown`, `evidence`가 포함된 추천 응답 |
| 김도영 → 김누리한 | 폼에서 정규화된 프로필·검색어와 공통 UI 컴포넌트 |
| 김누리한 → 김민세 | 정렬·필터 상태와 결과/근거/AI 설명 화면의 통합 빌드 |

## 기록 규칙

- 각 팀원은 `docs/progress/<member-id>.md` 하나만 유지한다.
- 다른 팀원의 진행 파일은 필요 없이 수정하지 않는다.
- 담당 경로 밖 변경이 필요하면 PR 설명이나 작업 기록에 영향과 이유를 남긴다.


## 자연어 대화 인계 · 2026-12-08

김민세 승인으로 CHAT-01에서 API·Lambda와 프론트의 대화 계약을 함께 변경한다. 김도영은 자연어 입력·조건 확인·선택형 복구, 김누리한은 새 결과 메시지·필터·설명·상세를 검수한다. 한이소의 결정론적 판정·순위는 유지하고 전민서의 DB에는 대화 테이블을 추가하지 않는다. 현재 계약 원본은 API.md의 `/api/chat`이며 이전 단계 fixture는 규칙 질문 회귀용으로 유지한다.

### 예시 답변 인계 · 최신 승인

CHAT-03은 설계/Figma 동기화이며 런타임 변경을 뜻하지 않는다. CHAT-04 구현에서 김민세가 API/Lambda의 근거 기반 예시 생성·검증을 연결하고, 김도영은 입력창 위 가로 스크롤 배지의 선택→초안 수정→전송/접근성을 검수한다. 고정 선택지 모드 대신 모델 응답을 렌더링하며, 김누리한은 기존 결과/상세 상태 보존을 검수한다. 공통 계약은 API.md의 예시 답변 생성 절이다.
