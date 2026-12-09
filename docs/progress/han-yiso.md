# 한이소 진행 기록

## 담당

- 현재 기준: 공식 출처 크롤러, 청크·JSON 임베딩, 규칙 판정, MySQL API 코사인 검색·추천순
- GitHub: `nobletem` (`admin` 권한 확인)
- BE-YS-01~05: 2026-12-09 기준 `DONE · 로컬`로 재검증됨. 재검증은 코드·fixture·API 계약을 바꾸지 않았다.
- 후속 BE-YS-06: 복지로 청년월세 본문 수집 복구, [GitHub Issue #22](https://github.com/what-is-team-name/minse-tv/issues/22), 상태 `READY`·담당 `nobletem`.
- AWS/RDS/Bedrock 라이브 검증은 사용자 보류 지시를 따른다.

## 이전 착수 기록 · 2026-12-08

- 배정 상태: REVIEW · 한이소 · BE-YS-03 · 2026-12-08 착수
- 작업: BE-YS-03 · 서버 규칙 엔진과 오프라인 판정의 경계를 같은 카탈로그·프로필·기준일로 비교하고 unknown·수동 심사·기간·hard rule 경계값을 고정한다.
- 브랜치: `feat/be-ys-03-eligibility` (`origin/main` f6ef06e 기준)
- 완료 조건: 서버·오프라인의 혜택별 `status`, `periodState`, `reasons`와 추가 질문의 `field`, `benefitCount`가 parity fixture에서 일치하고 API·웹·전체 검증 결과를 기록한다.
- 검증: 같은 시드와 기준일에서 경계값별 서버·웹 상태를 비교하고 차이를 기록
- 시작: [팀 시작표](../TEAM.md#12월-8일-시작표)의 절차대로 최신 main에서 브랜치를 연 뒤 이 기록에 본인 이름·작업 ID·실제 브랜치를 남긴다.
- 기준: [작업표](../TASKS.md), [개발 환경](../DEVELOPMENT.md), [API와 대화 예시](../API.md#프론트-인계용-대화-예시)

### 12월 7일 승인 전 기록

- ALG-01 결과 검토 준비
- BE-YS-01 공식 출처별 crawler adapter 설계

#### 다음 단계

1. ALG-02 규칙 단일 원본화
2. ALG-03 혜택별 근거 중복 제거·임계값 실험
3. ALG-04 추천 점수와 stable sort
4. ALG-06 golden set 20개 이상
5. BE-YS-02~05 파이프라인·관측성 통합

#### 막힌 점

- 추천 가중치와 API 계약 승인 대기
- DB-04 검색 쿼리와 공동 작업 필요

## 2026-12-08 · BE-YS-03 서버·오프라인 판정 parity 검증

- 작업 유형: 기능·검증. 동일한 혜택 snapshot, 프로필, 기준일을 서버 Python 엔진과 브라우저 TypeScript 엔진에 적용하는 계약 fixture를 추가했다.
- 검증 범위: `unknown`과 `false`·`0` 구분, `manualChecks`, 신청 기간의 시작 전·시작일·종료일·종료 후, `gte`·`lte`·`between` 경계, hard rule 실패 우선순위, 추가 질문 field·benefitCount·재질문 방지를 포함한다.
- 변경 파일: `apps/web/src/domain/eligibility/eligibility-parity.json`, `apps/web/src/domain/eligibility/evaluate.test.ts`, `apps/web/src/pages/assessment/conversationModel.test.ts`, `services/api/tests/test_eligibility.py`, `services/api/tests/test_conversation.py`, `docs/TASKS.md`.
- 서버와 오프라인 판정의 프로덕션 규칙에는 차이가 발견되지 않았다. parity fixture를 양쪽 테스트가 함께 사용하며 혜택별 `status`, `periodState`, `reasons`와 대화 단계 결과를 고정한다.
- 검증 결과: 서버 관련 테스트 29건 중 26건 통과·PostgreSQL 통합 3건 skip, crawler 2건 통과, `npm run verify` 통과(Web 18건·Lambda 6건·build 포함), Web parity/typecheck 통과, `git diff --check` 통과.
- 미검증: `TEST_DATABASE_URL`이 없어 실제 PostgreSQL/RDS의 활성 카탈로그와 snapshot 비교를 실행하지 못했다. 실 AWS·배포 환경은 이번 작업 범위가 아니다. 기준선은 `.venv`와 `npm ci`로 설치한 의존성에서 검증했다.
- 현재 Git: `feat/be-ys-03-eligibility`, 커밋 `5c17a20`을 origin에 push했다. PR [#11](https://github.com/what-is-team-name/minse-tv/pull/11)을 main 대상으로 열었다.
- 상태: `REVIEW`. PR 제출 완료, main 통합 전 팀 검토가 필요하다.
- 다음 단계: PR 리뷰 후 병합한다. `TEST_DATABASE_URL`이 제공되면 PostgreSQL/RDS catalog와 offline snapshot parity를 추가 확인한다.

## 2026-12-09 · 단독 전환 시점의 담당 경계 재검증 (이력)

- 작업 유형: 재개·조사. 현재 `docs/TASKS.md`의 단독 실행 규칙에 따라 한이소 명의 미완료 구현 작업은 없으며, BE-YS-01~05는 `DONE · 로컬`이다. AWS 라이브 검증은 사용자 지시에 따라 유보한다.
- 기준 상태: `main`이 `origin/main`과 동일하고 작업 트리는 진행 기록 수정 전까지 깨끗했다. 코드·fixture·API 계약은 변경하지 않았다.
- 확인한 경계: `domain/eligibility.py`의 unknown/false/0·기간·manual check 판정, `services/recommendations.py`의 후보 질문·검색 장애·필터·추천 결과, `domain/ranking.py`의 상태 우선·점수·stable sort, crawler의 공식 출처 본문·청크 처리와 장애 격리 테스트.
- 검증 결과: `npm ci` 후 `npm run verify` 성공(Web 36건, Lambda 11건, lint/typecheck/구조·스킬·데이터 검사/build 포함). `.venv`에 API·crawler 의존성을 설치한 뒤 API `unittest discover` 37건 성공(통합 DB 4건 skip), crawler 6건 성공(MySQL 1건 skip). Python `compileall`과 `git diff --check`도 성공했다.
- 미검증: `TEST_DATABASE_URL` 미설정으로 MySQL 통합 5건은 실행하지 못했다. 실제 RDS·Bedrock·AWS 배포와 공개 URL도 실행하지 않았다.
- 재개 지점: 구현 작업을 중복 수행하지 않는다. 새 요구가 생기면 현재 단독 책임자인 김민세의 작업표에서 미완료 항목을 다시 선택한다.

## 2026-12-09 · 팀 협업 재개 후 상태

- 앞선 재검증은 당시 단독 실행 문서를 기준으로 한 기록이다. 이후 사용자가 팀 협업을 재개했다.
- BE-YS-01~05의 로컬 완료·검증 결과는 유지한다. PR #20 검토에서 발견한 복지로 3자 본문 수집 문제는 별도 BE-YS-06 / Issue #22로 분리했고, 현재 READY 상태다.
- Issue #22는 기존 문서 보존, 유효한 공식 본문 경로, `sources.json`과 `official_url` 일치, 검색 근거 회귀 검증을 완료 조건으로 한다. 실제 RDS나 AWS 호출은 필요하지 않다.
