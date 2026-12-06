# Team

현재 작업 모드는 김민세 단독 개발이며 기본 브랜치는 `main`이다. 아래 역할과 담당 경로는 팀 작업 재개 시의 소유권 기준으로 유지한다.

| member_id | 이름 | GitHub (저장소 권한) | 주 담당 | 담당 경로 | 현재 작업 |
|---|---|---|---|---|---|
| s3min141 | 김민세 | `s3min141` (admin) | 설계·PM + 백엔드 | `docs/`, `services/api/src/dondream_api/{api,core,main.py}`, `services/ai-explainer/`, `infrastructure/` | 화면 설계와 추천 계약 확정 |
| kim-doyoung | 김도영 | `dyoung1811` (write) | 프론트엔드 — 랜딩·입력·인증 | `apps/web/src/pages/landing/`, `apps/web/src/pages/assessment/{ProfileForm,profileModel}.tsx`, `apps/web/src/shared/{ui,auth}/`, `apps/web/src/styles/` | React 화면 설계 승인 대기 |
| jeon-minseo | 전민서 | `minseo204` (write) | 데이터베이스 구현 | `database/`, `services/api/src/dondream_api/{repositories,migrations.py}`, DB 통합 테스트 | DB 계약·마이그레이션 점검 |
| kim-nurihan | 김누리한 | `HanTul` (write) | 프론트엔드 — 결과·정렬·필터 | `apps/web/src/pages/assessment/{AppPage,ResultsSection,ResultCard}.tsx`, `apps/web/src/domain/`, 결과 UI 테스트 | React 화면 설계 승인 대기 |
| han-yiso | 한이소 | `nobletem` (admin) | 백엔드 — 추천·크롤링·검색 | `services/api/src/dondream_api/{domain,services}/`, `services/crawler/`, 추천 테스트 | 추천 알고리즘 상세 설계 검토 |

## 협업 경계

- 김민세가 화면 목록·사용자 흐름·상태별 와이어프레임·반응형 기준을 승인하기 전에는 김도영·김누리한이 최종 UI 상세 구현을 시작하지 않는다. 현재 UI는 동작 검증용 프로토타입이다.
- 김민세는 API 요청·응답과 오류 계약을 소유하고, 한이소는 그 계약 안에서 추천·크롤링 서비스를 구현한다.
- 전민서는 DB 스키마와 쿼리 성능을 소유한다. 테이블·인덱스 변경은 한이소와 영향 검토 후 진행한다.
- `apps/web/src/pages/assessment/AppPage.tsx` 통합 책임자는 김누리한이며, 김도영은 폼·인증 모듈과 공통 컴포넌트를 별도 파일로 제공한다.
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

