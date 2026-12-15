# 전민서 진행 기록

## 담당

- 데이터베이스: MySQL 마이그레이션, 규칙·원문 스키마, JSON 임베딩 검색, 백업 (해커톤 전환 후 MySQL 8.4 기준)
- GitHub: `minseo204` (`write` 권한 확인)

## 2026-12-09 DB 완료 기록 재검증 (검토자)

- 배경: 최신 main(f66ab27)에서 DB-01/03/04/06은 김민세 단독 작업으로 `DONE · 로컬`이 됐다. 이전 PostgreSQL 기준 DB-01 작업은 폐기 대상이며 `git stash`(stash@{0}, stash@{1})에만 남아 있다.
- 목표: 독립 MySQL 8.4에서 DB 완료 주장을 재현한다. 코드 변경 없음.
- 환경: Docker `mysql:8.4`(8.4.13) 임시 컨테이너 `127.0.0.1:13306`, SUPER 없는 `dondream_check` 계정(DB 단위 DML·DDL 권한만), Python 3.12 venv `/tmp/dondream-verify-venv`. 검증 후 컨테이너 삭제.

### 결과

| 작업 | 확인 | 결과 |
|---|---|---|
| DB-01 | `python -m dondream_api.migrations` 연속 2회 | 통과. 2회차 후 schema_migrations·테이블·혜택 4건 동일, ledger checksum = 파일 SHA-256 |
| DB-01 | 적용된 001 파일 변조 후 실행 | 통과. `applied migration changed: 001_init.sql`로 거부 |
| DB-01 | 새 003 파일 추가 | 통과. 순서대로 1회만 적용, 재실행 skip |
| DB-01 | 실패하는 003(DDL 후 오류) | **문제**. MySQL DDL 자동 커밋으로 테이블은 남고 ledger 미기록, `GET_LOCK` 해제됨. 재실행 시 `1050 Table already exists`로 막힘. 롤백 불가이며 수동 정리 필요 |
| DB-02/04 | API unittest 37건 (TEST_DATABASE_URL 설정) | 통과, skip 0 |
| DB-03 | crawler unittest 6건 | 통과, skip 0. 실패 롤백·재시도·run 상태 검증 포함 |
| DB-03 | 다른 세션이 `dondream_crawler` 잠금 보유 중 `crawl()` | 통과. `crawler already running`, crawl_runs 기록 0 (자동 테스트에는 없음) |
| DB-06 | `export-catalog.py --check` | 통과 |
| DB-06 | mysqldump → 빈 DB 복원 → catalog check·migration 재실행 | 통과. 데이터 컬럼 MD5 일치. `updated_at`만 seed 재실행으로 갱신 |
| DB-04 | 2,000 청크(1024차원) `semantic_search` 20회 | **차이**. median 3,508ms / max 3,684ms. 기록(224ms)과 다름. 분해: SQL 전송 1,982ms, JSON 파싱 948ms, 코사인 619ms. 2 vCPU EC2 개발 서버 측정이며 RDS 수치 아님 |

### 미검증

- 실제 RDS MySQL 8.4.11, TLS(DATABASE_SSL_CA) 연결
- compose `api` 컨테이너 경로(`docker compose ... exec api`)

### 결정 결과

1. 실패 migration 처리: 003부터 "한 파일 정확히 한 문장" 규칙(PR #20)
2. 검색 지연: 실제 데이터 규모에서는 문제없어 BLOB 전환 보류(아래 실측)

## 2026-12-09 후속: migration 규칙·raw_text 확장·검토 반영 (PR #20)

- PR: https://github.com/what-is-team-name/minse-tv/pull/20 (리뷰어 s3min141), 브랜치 `feat/db-01-migrations`
- 커밋
  - 47aadc3: `statements()` 단일 문장 규칙, `test_migrations.py`, DEVELOPMENT.md 원칙·백업·수동 복구 절차
  - dddf704: 검토 반영. 0문장·2문장 이상 모두 거부, 경계 테스트, `;`·블록 주석 제약과 002 자동 복구 특례 문서화, TASKS DB-04 지연 기록 정정·DB-02 `DONE · 로컬`·HACK-01 시점 표기
  - e30d646: `003_source_raw_text_mediumtext.sql`. 62,000자 한국어 원문이 기존 TEXT에서 `1406 Data too long`으로 실패하던 것을 통합 테스트로 재현 후 수정
- 검증(임시 MySQL 8.4.13, 제한 계정): 빈 DB·기존 DB migration 각 2회 통과, 두 DB 모두 `raw_text` = mediumtext. API 43건·crawler 6건 통과(skip 0), `export-catalog.py --check`, `npm run verify` exit 0, `git diff --check` 통과
- 문장 2개 003 거부·문법 오류 단일 003 무흔적 실패·수정 후 재실행 적용 확인
- 실페이지 측정(읽기 전용 GET, 크롤러 정제 그대로): 4출처 합계 26청크, 최장 27,553바이트. 검색 지연은 80청크 median 143ms, 상한 320청크 median 568ms
- 발견: 복지로 청년월세 출처 본문이 `'복지로'` 3자로 수집됨 → [#22](https://github.com/what-is-team-name/minse-tv/issues/22), 담당 한이소(`nobletem`)

### 미검증

- 실제 RDS MySQL 8.4.11, TLS(DATABASE_SSL_CA) 연결
- `docker compose` CLI 자체(이 EC2에 compose 플러그인 없음). 같은 Dockerfile·환경 변수·네트워크 별칭 `db`로 `docker build`/`docker run` 재현은 통과(아래)
- 크롤러 동시 실행 차단 자동 테스트(수동 확인만)

### 2026-12-09 API 컨테이너 migration 경로

- `infrastructure/docker/api.Dockerfile` 이미지 + `mysql:8.4` 컨테이너, compose.yaml과 같은 `DATABASE_URL=mysql://campusfit:...@db:3306/campusfit`·`DEMO_MODE=true`·`AWS_REGION=us-east-1`
- `docker exec <api> python -m dondream_api.migrations` 2회 통과, ledger 001~003, 혜택 4건, `raw_text` = mediumtext
- `GET /health` 200, `POST /api/recommend` 200: count 4, `source: rds-mysql`, `saved: false`, 4건 모두 officialUrl·verifiedAt 포함
- 검증 컨테이너·네트워크·이미지 삭제

### 재개 지점

- Git: `feat/db-01-migrations` HEAD = PR #20 최신 커밋, origin/main 139f895 병합 포함
- 다음(기록 당시): PR #20 검토·병합, #22 해결 후 실제 수집 데이터로 검색 지연 재측정
- 재현: `docker run -d --name dondream-verify-mysql -p 127.0.0.1:13306:3306 -e MYSQL_ROOT_PASSWORD=verify-root-only -e MYSQL_DATABASE=campusfit_verify mysql:8.4` 후 [개발 환경](../DEVELOPMENT.md#mysql-통합-검증) 절차 실행

### 김민세 검토 후속 · 2026-12-09

- PR #20은 최종 head `42b8a0d`까지 검토 후 merge commit `85ab9c2`로 `what-is-team-name/minse-tv/main`에 병합됐다. 완료 브랜치는 삭제됐다.
- 검토 환경에서 `npm run verify` 통과(Web 36, Lambda 11), API 43건 중 DB 통합 5건 skip, crawler 6건 중 MySQL 통합 1건 skip, Python `compileall` 통과. Docker가 없어 통합 테스트는 이 환경에서 재현하지 못했다.
- PR 제출자의 제한 계정 MySQL 8.4.13 결과(API 43·crawler 6, skip 0, migration 재실행 및 `raw_text` MEDIUMTEXT 확인)는 PR 설명과 이 기록의 위 테스트 결과에 남아 있다.
- PR #20에서 새로 발견한 복지로 본문 수집 문제는 [Issue #22](https://github.com/what-is-team-name/minse-tv/issues/22)로 분리되어 한이소에게 배정됐다. DB-01/03/04/06의 DB 변경은 병합 완료다.

### API 컨테이너 검증 기록 보완 · PR #23

- 김민세는 원격 PR #23의 문서 변경을 검토했다. 병합 commit `8d44c67`에서 `infrastructure/docker/api.Dockerfile` 이미지와 MySQL 8.4 컨테이너를 compose와 같은 환경 변수 및 `db` 네트워크 별칭으로 실행한 결과가 기록됐다.
- 기록된 검증: migration 연속 2회, `GET /health` 200, `POST /api/recommend` 200. `docker compose` CLI와 실제 RDS는 미검증으로 명시되어 있다.
- PR #23은 코드 변경 없이 진행 기록만 보완했고 main 병합 및 원격 브랜치 삭제를 확인했다.
