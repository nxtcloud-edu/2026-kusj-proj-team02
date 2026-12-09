# MVP Tasks

상태: `TODO`, `READY`, `IN_PROGRESS`, `BLOCKED`, `REVIEW`, `DONE`

한 작업에는 최종 책임자 한 명만 둔다. 협업이 필요하면 완료 기준에 검토자를 적는다. `DONE`은 코드·문서와 검증 증거가 모두 있을 때만 사용한다.

## 현재 기준선

기존 UI 프로토타입을 승인된 Figma 대화 UI로 교체했다. FE-MS-01은 로컬 프론트 선구현이며, 팀원 검수·실 Cognito/DB/Bedrock 통합과 배포는 아래 후속 작업으로 남는다. 아래 작업은 이미 확인된 기반이다.

| ID | 작업 | 담당 | 상태 | 완료 증거 |
|---|---|---|---|---|
| BASE-01 | 조직 저장소·브랜치·CI 구성 | 김민세 | DONE | PR #1, CI 성공 |
| BASE-02 | `/`·`/app/` 정적 라우팅과 데모 흐름 | 김민세 | DONE | `npm run build`, 두 경로 응답 |
| BASE-03 | 세 상태 결정론적 판정 프로토타입 | 김민세 | DONE | Vitest 6건·Python 3건 테스트 |
| BASE-04 | 공식 출처 기반 시드 4건 | 김민세 | DONE | URL·기준일·신청 기간 포함 |
| BASE-05 | EC2·RDS·Lambda·Cognito Terraform 초안 | 김민세 | REVIEW | CI `fmt/init/validate` 통과, AWS apply 전 |
| BASE-06 | 크롤러·청크·pgvector 검색 초안 | 김민세 | REVIEW | 실 RDS·Bedrock 통합 전 |
| BASE-07 | 돈드림 전용 설계·프론트·백엔드·실행·검증 스킬 7종 | 김민세 | DONE | Kiro skill resource 연결, 필수 목록·참조 검사와 `npm run check:skills` 통과 |
| BASE-08 | 프론트 React·TypeScript·Vite 전환 | 김민세 | DONE | `/`·`/app/` React 진입점, ESLint·타입 검사·컴포넌트/규칙 테스트·Vite build 통과 |
| BASE-09 | 모노레포 책임 경계 재설계·마이그레이션 | 김민세 | DONE | `apps/`, `services/`, `database/`, `infrastructure/`, `tooling/` 구조와 경계 검사·계약 테스트·문서 반영 |

## 김민세 프론트 선구현 · 2026-12-08

팀장 요청으로 `feat/figma-frontend-preimplementation`에서 승인된 대화 UI를 선구현한다. 작업 유형은 기능이다. 아래 프론트 작업은 선구현 검수와 보완으로 전환했다. 선구현 브랜치를 main에 PR 통합한 뒤 최신 main에서 팀원 작업을 시작한다.

| ID | 담당 | 상태 | 완료 기준 |
|---|---|---|---|
| FE-MS-01 | 김민세 | DONE | Figma 대화·응답별 필터·상세·계정 UI, 단계 API/오프라인 연결. npm run verify 및 Chrome 390/768/1440px 검증 통과. 증거: progress/s3min141.md의 최종 인계. 실 인증·저장은 후속 게이트 유지 |

초기 장식형 랜딩은 제거하고 동일 토큰의 간결한 소개·체험 진입 화면으로 교체한다. `/` 소개와 `/app/` 서비스라는 과목 필수 정적 라우팅은 유지한다. 실 Cognito·프로필 저장은 BE-MS-02 및 DB-05 의존성을 유지한다.

## 0. 협업 준비

| ID | P | 작업 | 담당 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|---|
| COLLAB-01 | 0 | 팀원 GitHub 사용자명·조직 접근 확인 | 김민세 | DONE | 없음 | 5명 계정과 저장소 권한(admin 2명, write 3명)을 `docs/TEAM.md`에 기록·검증 |
| COLLAB-02 | 0 | 담당 경로·브랜치·PR 규칙 공유 | 김민세 | BLOCKED | COLLAB-01 | FE-NH-01·BE-YS-03 브랜치와 PR은 확인했으나 FE-DY-01·DB-01의 원격 브랜치·progress 착수 기록 대기 |

[12월 8일 시작표](TEAM.md#12월-8일-시작표)에 개인별 브랜치·첫 작업·착수 확인 절차를 정리했다. 네 팀원의 확인 후 COLLAB-02를 닫는다.

## 1. 화면 설계 승인 게이트 — 김민세

DES-05 승인으로 프론트 구현을 시작한다. 팀원의 실제 브라우저 검수는 FE·INT 작업에서 기록한다.

| ID | P | 작업 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|
| DES-01 | 0 | 화면 목록·정보 구조·브랜드 표기 확정 | DONE | 없음 | Figma v2에 10개 화면과 한글 `돈드림` 단독 표기 원칙 반영 |
| DES-02 | 0 | 핵심 사용자 흐름과 3분 시연 동선 설계 | DONE | DES-01 | 정상 흐름, 로그인/게스트 분기, 6개 예외 흐름과 AI 경계 반영 |
| DES-03 | 0 | 데스크톱 저충실도 와이어프레임 | DONE | DES-02 | 1440px 10개 화면의 영역·정보 우선순위·CTA 확정 |
| DES-04 | 0 | 모바일·반응형·상태 화면 와이어프레임 | DONE | DES-03 | 768px·390px 각 10개 화면과 8개 시스템 상태 반영 |
| DES-05 | 0 | 디자인 토큰·컴포넌트·상호작용 승인 | DONE | DES-04 | 2026-12-07 김민세가 누적 대화·응답별 필터·상세 복귀의 세 기기 시안을 구현 기준으로 승인. 추가 디자인 개선은 작업별 PR에서 검토 |

[승인된 대화형 설계](SCREEN_DESIGN_BRIEF.md#대화형-혜택-탐색-변경-계획)를 기준으로 구현한다. FE-NH-01은 현행 결과 필드로 시작하고, 정렬·필터는 ALG-05 이후 FE-NH-02에서 연결한다.

## 2. 추천 알고리즘 계약

| ID | P | 작업 | 담당 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|---|
| ALG-01 | 0 | 추천 단계와 불변 규칙 확정 | 김민세 | DONE | 없음 | 기본정보→전체 후보→필요 항목 집계·재질문 방지→세 상태 판정→벡터 검색→상태 내 점수 정렬→AI 설명 순서와 “AI는 상태 변경 금지” 확정. 단계 API와 회귀 테스트는 6dd6bd5, 점수 구현은 ALG-04 |
| ALG-02 | 0 | 자격 규칙 스키마 단일 원본화 | 한이소 | DONE | ALG-01, DB-02 | 프론트/백엔드 중복 규칙 제거, RDS 규칙을 API와 오프라인 fixture가 함께 사용 |
| ALG-03 | 0 | pgvector 검색 임계값·중복 제거 설계 | 한이소 | DONE | ALG-01 | 혜택별 최대 2개 청크, 최고 유사도 유지, 임계값과 top-k를 설정 계약과 예시 행을 전민서에게 전달. SQL·실측은 DB-04 |
| ALG-04 | 0 | 추천 점수와 동점 규칙 구현 | 한이소 | DONE | ALG-01, ALG-03 | 상태 우선순위를 침범하지 않는 0~100 점수, score breakdown, 안정적 tie-breaker 제공 |
| ALG-05 | 0 | 정렬·필터 API 계약 확정 | 김민세 | DONE | ALG-01, DES-02 | 추천순/마감순/최근 확인순, 상태/분야/신청상태/기관 필터의 요청·응답·기본값 명세 |
| ALG-06 | 0 | 추천 golden set·회귀 테스트 | 한이소 | DONE | ALG-04 | 최소 20개 프로필×질의 fixture, 상태·순위·필터·동점·검색 실패 테스트 |
| ALG-07 | 0 | AI 설명 근거 계약 보강 | 김민세 | DONE | ALG-04 | Lambda 입력에 점수 근거와 고유 공식 청크만 포함, 상태·마감 왜곡 방지 테스트 |

검증 근거는 [추천 API 계약](API.md#추천-결과-조회-계약-alg-0207), [22개 기대 결과](../services/api/tests/fixtures/ranking.csv), [DB 통합 테스트](../services/api/tests/test_postgres_integration.py), [설명 테스트](../services/ai-explainer/tests/core.test.mjs)에 기록했다.

### 목표 추천순 정의

1. `지원 가능` → `확인 필요` → `지원 어려움` 그룹 순서는 절대 바꾸지 않는다.
2. 같은 그룹 안에서만 추천 점수를 사용한다.
3. 점수는 조건 충족도 25, 자연어 의미 관련도 40, 마감 긴급도 15, 데이터 최신성 10, 규칙·데이터 완전성 10을 기본으로 한다.
4. 검색어가 없으면 의미 관련도 항목을 제외하고 나머지 항목을 100점으로 정규화한다.
5. 최종 응답은 총점뿐 아니라 `scoreBreakdown`과 공식 근거를 제공한다.
6. 유사도 임계값과 가중치는 golden set 결과를 보고 조정하며 코드에 숨은 상수로 두지 않는다.

## 3. 프론트엔드 — 김도영

담당 범위: 랜딩, 앱 shell, 입력 폼, Cognito/게스트, 공통 스타일·반응형 기반.

| ID | P | 작업 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|
| FE-DY-01 | 0 | 선구현 공통 UI·입력 접근성 검수 | READY | DES-05 | 김민세 선구현을 검토하고 토큰·입력 안내·키보드·모바일 접근성을 보완. 실제 브라우저 검수 기록과 첫 PR 제출 |
| FE-DY-02 | 0 | 간결한 소개 페이지 최종 검수 | BLOCKED | FE-DY-01 | 문제·가치·흐름·신뢰·CTA·팀 역할, 모바일/노트북 일치 |
| FE-DY-03 | 0 | 대화 입력·수정·초기화 실서버 검수 | READY | DES-05, BE-MS-01 | step 계약의 question/results 분기, 누적 답·모름·답변 수정, 재시도·키보드 입력 검증 |
| FE-DY-04 | 0 | Cognito 로그인·로그아웃·게스트 모드 UI | BLOCKED | DES-05, BE-MS-02 | PKCE callback, 만료·오류, 게스트 전환, 저장 여부 안내 |
| FE-DY-05 | 1 | 공통 반응형·접근성 1차 검수 | BLOCKED | FE-DY-02, FE-DY-04 | 390/768/1440px, tab 순서, label, 대비, reduced motion 점검 기록 |

## 4. 프론트엔드 — 김누리한

담당 범위: 결과, 정렬·필터, 혜택 상세·공식 근거, AI 설명, 결과 상태 테스트.

| ID | P | 작업 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|
| FE-NH-01 | 0 | 선구현 결과·상태 카드 검수 | REVIEW | DES-05 | ConversationResults를 fixture/실 API로 대조. 세 상태·점수·서류·링크와 두 메시지 상세 복귀를 검수하고 첫 PR 제출 |
| FE-NH-02 | 0 | 정렬·필터 계약 대조·보완 | BLOCKED | FE-NH-01, ALG-05 | 3개 정렬·4개 필터, 조합, 건수, active chip, 전체 초기화, URL/상태 보존 |
| FE-NH-03 | 0 | 상세·공식 근거 실데이터 검수 | BLOCKED | FE-NH-01, ALG-03 | 중복 제거된 근거, 출처 URL, 수집·확인일, 확인 필요 경고 표시 |
| FE-NH-04 | 0 | AI·빈 결과·오류 실서버 검수 | BLOCKED | DES-05, ALG-07 | 구현·계약·브라우저/CI 검증 완료. RDS 보안 그룹/VPC 경로와 AI Lambda 이름·권한이 준비되면 실제 Lambda 성공·지연을 검수하고 상태 왜곡 없음 확인 |
| FE-NH-05 | 1 | 결과·필터 프론트 테스트 | BLOCKED | FE-NH-02, FE-NH-04 | 조합 필터, 정렬 안정성, 빈 결과, 초기화, 접근성 자동·수동 테스트 |

## 5. 데이터베이스 — 전민서

| ID | P | 작업 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|
| DB-01 | 0 | PostgreSQL 마이그레이션 체계 확정 | READY | 없음 | 순서·재실행·rollback 원칙, schema version, 로컬/RDS 동일 실행 |
| DB-02 | 0 | 혜택·규칙 스키마 제약 보강 | DONE | ALG-01 | rule JSON 검증, URL·날짜·상태·slug 제약과 잘못된 데이터 거부 테스트 |
| DB-03 | 0 | 원문 버전·크롤링 실행 멱등성 보강 | BLOCKED | DB-01 | URL+hash 중복 방지, 실행 상태·오류·변경 이력, 재시도 안전성 |
| DB-04 | 0 | pgvector 인덱스·혜택별 검색 쿼리 구현 | BLOCKED | DB-01, ALG-03 | HNSW, 혜택별 top chunk 중복 제거, EXPLAIN·지연시간 기록 |
| DB-05 | 1 | 로그인 프로필·저장 혜택 개인정보 정책 반영 | READY | BE-MS-01 | 명시적 저장 동의, 최소 필드, 삭제 경로, guest 미저장 DB 테스트 |
| DB-06 | 1 | 시드·백업·복구·성능 점검 | BLOCKED | DB-02, DB-04 | 공식 시드 검증, 백업/복구 재현, 발표 데이터량에서 쿼리 성능 기록 |

## 6. 백엔드 — 김민세

담당 범위: 제품·API 계약, 인증/개인정보, Lambda AI, AWS 통합·배포.

| ID | P | 작업 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|
| BE-MS-01 | 0 | OpenAPI 요청·응답·오류 계약 확정 | DONE | ALG-01, ALG-05 | recommend/filter/detail/evidence/AI/health 계약과 예시 fixture 및 동의 저장·삭제 계약 승인 (DB-05 입력) |
| BE-MS-02 | 0 | Cognito·게스트 권한과 프로필 저장 정책 구현 | BLOCKED | DB-05 | JWT 검증, token_use/client 확인, 동의 기반 저장, guest 미저장 테스트 |
| BE-MS-03 | 0 | Lambda-Bedrock 호출·비용·오류 제어 보강 | DONE | ALG-07 | timeout, token/input 제한, 동시성, 재시도 금지 범위, CloudWatch 지표 |
| BE-MS-04 | 0 | Terraform plan·IAM 최소권한·비용 검토 | BLOCKED | AWS 권한 | 실제 plan 검토, 보안 그룹·secret·role·예상 비용 승인 |
| BE-MS-05 | 0 | AWS 배포·GitHub Actions·실 URL 검증 | BLOCKED | BE-MS-02~04, INT-03 | 수동 승인 배포, vars/secrets, S3/EC2/RDS/Lambda/Cognito 실동작 |

## 7. 백엔드 — 한이소

담당 범위: 크롤러, 임베딩·검색, 추천 엔진과 회귀 테스트.

| ID | P | 작업 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|
| BE-YS-01 | 0 | 공식 출처별 crawler adapter 분리 | BLOCKED | DB-03 | 한국장학재단·복지로·K-패스별 본문 선택자, 공통 fallback, fixture 테스트 |
| BE-YS-02 | 0 | 청크·임베딩 파이프라인 멱등성 구현 | BLOCKED | DB-03 | 변경 문서만 재임베딩, chunk 버전, 실패 재시도, 비용·건수 로그 |
| BE-YS-03 | 0 | 자격 판정 엔진 단일 원본 구현 | REVIEW | ALG-02 | unknown/manual/period/hard rule 처리와 경계값 테스트 |
| BE-YS-04 | 0 | 벡터 검색·추천 점수·필터 서비스 구현 | BLOCKED | ALG-03~05, DB-04 | 중복 없는 evidence, score breakdown, stable sort, 필터 조합 API |
| BE-YS-05 | 1 | 크롤러·추천 관측성과 장애 격리 | BLOCKED | BE-YS-02, BE-YS-04 | crawl_runs, 로그, 검색 실패 시 규칙 결과 유지, 알람 기준·통합 테스트 |

## 8. 통합·검수·발표

| ID | P | 작업 | 담당 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|---|
| INT-01 | 0 | DB↔추천 서비스 계약 통합 | 전민서 | BLOCKED | DB-04, BE-YS-04 | migration부터 추천 쿼리까지 docker compose 통합 테스트 |
| INT-02 | 0 | API↔프론트 계약 통합 | 김민세 | BLOCKED | BE-MS-01, FE-DY-03, FE-NH-04 | fixture와 실제 API 응답 일치, 오류 코드별 화면 확인 |
| INT-03 | 0 | 로컬 전체 E2E·오프라인 데모 검증 | 김민세 | BLOCKED | INT-01, INT-02, FE-DY-04, FE-NH-02, FE-NH-03 | 로그인·게스트 진입, 검색과 AI 성공·실패 및 오프라인 안내 검증. 서로 다른 두 추천 메시지에서 각각 필터 적용 → 카드 상세 → 공식 링크 확인 → 같은 메시지·카드 복귀 시 필터·포커스·스크롤 복원 확인 |
| INT-04 | 0 | 모바일·노트북·접근성 최종 검수 | 김도영 | BLOCKED | FE-DY-05, FE-NH-05, INT-03 | 390/768/1440px와 키보드·스크린리더 핵심 흐름 기록 |
| INT-05 | 0 | AWS 라이브 경계 검증 | 김민세 | BLOCKED | BE-MS-05 | CloudFront→EC2→RDS→Lambda→Bedrock 및 crawler timer 증거 |
| INT-06 | 0 | 3분 데모 시나리오·포스터·QR | 김민세 | BLOCKED | INT-04, INT-05 | 실제 리허설, QR 새 브라우저 확인, 발표 역할 배정 |
| INT-07 | 0 | 장애 대비 백업 시연본 | 김누리한 | BLOCKED | INT-03 | 오프라인 데모 빌드, 주요 화면 캡처/녹화, 복구 안내 |

## 작업 선택 규칙

1. 각자 `IN_PROGRESS` 작업을 먼저 재개한다.
2. 진행 중인 작업이 없으면 본인 진행 기록의 명시적 첫 배정이 여전히 READY이고 선행 조건이 충족됐는지 확인하고 그 작업을 선택한다. 배정표는 [팀 시작표](TEAM.md#12월-8일-시작표)를 따른다.
3. 첫 배정을 마쳤으면 본인 READY 중 발표에 필요한 후속 작업의 선행 조건을 먼저 해소한다. P1도 선택할 수 있다. 예를 들어 DB-05는 BE-MS-02를, FE-DY-05는 INT-04를 연다. 같은 조건이면 P0부터, 같은 우선순위면 표의 위쪽부터 하나를 선택한다.
4. 프론트 상세 UI는 `DES-05` 전에는 시작하지 않는다.
5. 계약·스키마 변경은 소비자에게 먼저 알리고 김민세 승인을 받는다.
6. 완료 시 테스트·명령·스크린샷 또는 배포 URL을 본인 `docs/progress/<member-id>.md`에 기록한다.

## 자연어 대화 전환 · 2026-12-08 승인

기존 ALG 완료와 프론트 선구현 이력은 유지한다. 새 대화 계약의 검증은 아래 작업으로 구분한다. BE-MS-01의 단계 계약을 CHAT-01이 확장하며 FE-DY-03·FE-NH-04·INT-02/03은 `/api/chat`도 검수한다.

| ID | P | 작업 | 담당 | 상태 | 선행 | 완료 기준 |
|---|---:|---|---|---|---|---|
| CHAT-01 | 0 | 서버 통제 자연어 대화·조건 확인·복구 | 김민세 | DONE | BE-MS-01, ALG-07 | 제한된 도구 계약, 서버 검증, React 연결, 자동 테스트와 세 폭 브라우저 흐름 |
| CHAT-02 | 0 | 실 Bedrock 품질·지연·비용 검증 | 김민세 | BLOCKED | CHAT-01, AWS 모델 접근 | 실제 한국어 발화/부정/모름/수정/범위 밖/공격 입력 평가, p50/p95와 호출·토큰 비용 기록, 3분 시연 |
| CHAT-03 | 1 | 확인 카드·복구 상태 Figma 동기화 | 김민세 | DONE | CHAT-01 | 세 폭 69화면 구조·대표 캡처 검수, 예시 배지 27개는 초안만 변경, 누락 목적지 0. 설계문서 동기화. 실제 생성·웹 구현은 CHAT-04. Figma 없이 구현하는 docs/design 팩(39 PNG·가이드·manifest) 제공 |

MCP는 현재 구현 범위에 포함하지 않는다. 외부 소비자가 생기면 동일 서버 기능의 어댑터로 검토한다. 실 AWS 검증 전에는 모델 품질·운영 완료를 주장하지 않는다.

| CHAT-04 | 1 | 근거 기반 모델 예시 답변·배지 입력 구현 | 김민세 | REVIEW | CHAT-03 | API.md 승인 계약: suggest_answers·후보 검증·suggestedReplies·선택 후 수정/전송·조건 확인·생성 실패·시간 예산·세 폭/키보드 검증. 기존 별도 선택형 UI 교체 |

CHAT-01 로컬 완료 증거: `npm run verify`(Web 16·Lambda 6), API 24 통과·DB 3 skip, crawler 2, 고정 모델/카탈로그를 사용한 HTTP+브라우저 390/768/1440px 및 키보드 320px. 상세 명령은 김민세 progress의 CHAT-01 최종 검증을 따른다. 실 모델·DB·배포는 이 완료에 포함하지 않는다.
