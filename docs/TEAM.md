# Team

2026-12-09 사용자가 팀 협업 재개를 확인했다. 역할·경로는 아래 표와 `TASKS.md`를 따른다. 전민서의 DB PR #20, 컨테이너 migration 검증 기록 PR #23, 팀·설계 상태 정리 PR #21이 최신 main에 병합됐고 완료 브랜치는 삭제됐다. Han의 BE-YS-01~05 재검증 기록이 main에 있으며, 복지로 본문 이슈 #22는 한이소에게 배정된 READY 후속이다. AWS 배포·AWS 호출 테스트는 유보한다.

| member_id | 이름 | GitHub (저장소 권한) | 주 담당 | 담당 경로 | 마지막 기록 작업 |
|---|---|---|---|---|---|
| s3min141 | 김민세 | `s3min141` (admin) | 설계·PM + 백엔드 | `docs/`, `services/api/src/dondream_api/{api,core,main.py}`, `services/ai-explainer/`, `infrastructure/` | INT-04·COLLAB-02 DONE · 로컬, PR #21 main 병합 |
| kim-doyoung | 김도영 | `dyoung1811` (write) | 프론트엔드 — 랜딩·입력·게스트 | `apps/web/src/pages/landing/`, `apps/web/src/pages/assessment/conversationModel.ts`, `apps/web/src/shared/ui/`, `apps/web/src/styles/` | FE-DY-01 공통 UI·대화 셸 통합 완료(기록상) |
| jeon-minseo | 전민서 | `minseo204` (write) | 데이터베이스 구현 | `database/`, `services/api/src/dondream_api/{repositories,migrations.py}`, DB 통합 테스트 | DB-01 PR #20 병합; DB 완료 기록 재검증 |
| kim-nurihan | 김누리한 | `HanTul` (write) | 프론트엔드 — 결과·정렬·필터 | `apps/web/src/pages/assessment/{AppPage,ConversationResults}.tsx`, `apps/web/src/domain/`, 결과 UI 테스트 | FE-NH-02/04 PR #17/#18 통합 완료(기록상) |
| han-yiso | 한이소 | `nobletem` (admin) | 백엔드 — 추천·크롤링·검색 | `services/api/src/dondream_api/{domain,services}/`, `services/crawler/`, 추천 테스트 | BE-YS-01~05 로컬 재검증 완료; BE-YS-06 / Issue #22 READY |

## 프론트 선구현 진행 안내

이 단락은 최초 통합 당시의 작업 인계 기록이다. 프론트 선구현과 대화 설계는 이후 main에 통합됐고, MySQL·게스트 전환도 현재 main에 반영됐다. 현재 작업은 `TASKS.md`와 각 팀원의 최신 진행 기록으로 확인한다. 계정·인증·프로필 저장은 제외하고 실 MySQL·AI 공급자 검증은 보류 중이다.

## 12월 8일 시작표

이 표는 최초 배정 이력이다. 당시 브랜치와 과제 상태를 현재 작업으로 간주하지 않는다. 전민서의 `feat/db-01-migrations`는 PR #20, 문서 작업 브랜치들은 PR #21·#23 병합 후 삭제됐으며, 현재 원격에는 작업 브랜치가 없다.

당시 각 팀원이 이름을 눌러 진행 기록을 열고 첫 작업을 시작하도록 안내한 절차다. 현재 작업 선택은 [작업표](TASKS.md), 화면 기준은 [승인된 Figma](https://www.figma.com/design/0Rn727TJHKxcOMELICz9gQ), API 기준은 [API 계약](API.md)과 [자연어 대화 fixture](../services/api/tests/fixtures/chat-contract.json)를 따른다.

| 진행 기록 | 첫 작업 | 작업 브랜치 | 첫 결과물 |
|---|---|---|---|
| [김도영](progress/kim-doyoung.md) | FE-DY-01 | `feat/fe-dy-01-ui-shell` | 선구현 셸·버튼·입력의 키보드·모바일 접근성을 검수하고 보완 PR 제출 |
| [김누리한](progress/kim-nurihan.md) | FE-NH-01 | `feat/fe-nh-01-result-cards` | 선구현 결과·필터·상세를 fixture/실 API와 대조하고 보완 PR 제출. AppPage 통합 담당 |
| [전민서](progress/jeon-minseo.md) | DB-01 | `feat/db-01-migrations` | 빈 로컬 DB부터 마이그레이션 순서·버전·재실행·롤백 원칙 확정 |
| [한이소](progress/han-yiso.md) | BE-YS-03 | `feat/be-ys-03-eligibility` | 기존 판정 엔진과 오프라인 판정의 경계 비교. unknown·수동 심사·기간·탈락 이유 검증 |

1. 로컬 변경은 먼저 확인·보존한다. 깨끗한 작업 트리에서 `git fetch origin` 후 `git switch -c <표의 브랜치> origin/main`으로 시작한다. 이미 생성한 브랜치는 `git switch <브랜치>`로 재개한다.
2. 각자 진행 기록에 **이름 · 작업 ID · 실제 브랜치**를 남기고 해당 작업을 IN_PROGRESS로 바꾼다. 첫 PR은 main을 대상으로 열고 변경 범위와 검증 결과를 적는다. 공통 계약 변경은 소비자와 김민세가 함께 검토한다.
3. 김민세는 네 사람의 기록 또는 회의 중 직접 확인한 결과를 대조한다. 네 명 모두 자신의 작업과 브랜치를 확인하면 COLLAB-02를 DONE으로 바꾼다.

## 협업 경계

- 김민세가 DES-05를 승인했다. 김도영·김누리한은 작업표의 READY 항목부터 시작한다. 김민세 선구현을 기반으로 담당 영역을 검수·보완한다.
- 김민세는 API 요청·응답과 오류 계약을 소유하고, 한이소는 그 계약 안에서 추천·크롤링 서비스를 구현한다.
- 전민서는 DB 스키마와 쿼리 성능을 소유한다. 테이블·인덱스 변경은 한이소와 영향 검토 후 진행한다.
- `apps/web/src/pages/assessment/AppPage.tsx` 통합 책임자는 김누리한이며, 김도영은 chatModel·게스트 입력과 공통 컴포넌트를 별도 파일로 제공한다.
- 공통 계약 변경은 관련 담당자와 김민세의 검토 후 병합한다.

## 인수인계 계약

| 제공자 → 소비자 | 계약 |
|---|---|
| 김민세 → 프론트 2명 | 승인된 화면 명세, 디자인 토큰, API/OpenAPI 계약 |
| 전민서 → 한이소 | 마이그레이션, MySQL 청크 조회·코사인 검색 계약, 트랜잭션·제약 조건 |
| 한이소 → 김민세·프론트 | `status`, `recommendationScore`, `scoreBreakdown`, `evidence`가 포함된 추천 응답 |
| 김도영 → 김누리한 | 폼에서 정규화된 프로필·검색어와 공통 UI 컴포넌트 |
| 김누리한 → 김민세 | 정렬·필터 상태와 결과/근거/AI 설명 화면의 통합 빌드 |

## 기록 규칙

- 각 팀원은 `docs/progress/<member-id>.md` 하나만 유지한다.
- 다른 팀원의 진행 파일은 필요 없이 수정하지 않는다.
- 담당 경로 밖 변경이 필요하면 PR 설명이나 작업 기록에 영향과 이유를 남긴다.

## AI 공급자 선택 · 2026-12-12

CHAT-05에서 김민세가 기존 `services/ai-explainer` Lambda에 Gemini/Bedrock 선택 어댑터를 추가했다. 운영 환경은 `AI_PROVIDER` 하나로 공급자를 선택하며 코드 기본값은 Gemini다. 선택한 호출만 수행하고 자동 fallback하지 않는다. 웹/API 대화 계약은 바꾸지 않았으며 Gemini 키는 Lambda 서버 환경에만 둔다. 로컬 어댑터·저장소 검증을 마쳤고 실제 모델 호출·AWS 변경은 미검증이다.


## 자연어 대화 인계 · 2026-12-08

김민세 승인으로 CHAT-01에서 API·Lambda와 프론트의 대화 계약을 함께 변경한다. 김도영은 자연어 입력·조건 확인·선택형 복구, 김누리한은 새 결과 메시지·필터·설명·상세를 검수한다. 한이소의 결정론적 판정·순위는 유지하고 전민서의 DB에는 대화 테이블을 추가하지 않는다. 현재 계약 원본은 API.md의 `/api/chat`이며 이전 단계 fixture는 규칙 질문 회귀용으로 유지한다.

### 예시 답변 인계 · 최신 승인

CHAT-03은 설계/Figma 동기화이며 런타임 변경을 뜻하지 않는다. CHAT-04에서 김민세가 API/Lambda의 근거 기반 예시 생성·검증을 연결하고, 김도영은 입력창 위 가로 스크롤 배지의 선택→초안 수정→전송/접근성을 검수한다. 고정 선택지 모드 대신 모델 응답을 렌더링하며, 김누리한은 기존 결과/상세 상태 보존을 검수한다. 공통 계약은 API.md의 예시 답변 생성 절이다.

### 해커톤 전환 인계 · 2026-12-08

김민세 요청으로 공통 DB/source 계약과 배포·게스트 화면을 함께 전환했다. 전민서는 MySQL migration·JSON 청크·제약과 실 RDS를 확인하고, 한이소는 API 코사인 순위/근거 동등성과 실제 지연을 확인한다. 프론트 담당은 account/profile/save-consent 제외 및 게스트 새 대화·미저장 안내를 검수한다. 김민세는 기존 역할·US Bedrock·수동 HTTPS 배포를 검증한다. 과거 progress의 PostgreSQL/Cognito/Actions 계획은 이력이며 현재 실행 지시가 아니다.
