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

### 막힌 점·결정 필요 (김민세)

1. ~~실패 migration 처리 원칙~~ → 아래 2026-12-09 후속에서 "한 파일 한 DDL 문장" 규칙으로 구현(검토 대기)
2. 검색 지연: 아래 재측정 결과 참고. float32 BLOB 전환은 크롤러·API·스키마 변경이라 한이소·김민세 검토 필요

## 2026-12-09 후속: migration 규칙 구현·검색 재측정

- 변경(미커밋): `services/api/src/dondream_api/migrations.py`에 `statements()` 추가. 003부터 DDL 문장 2개 이상인 파일을 DB 연결 전에 거부하고, 001만 기존 예외(`IF NOT EXISTS`로 재실행 안전). 기존 001·002 SQL·checksum은 그대로. `services/api/tests/test_migrations.py` 4건 추가. `docs/DEVELOPMENT.md`에 앞으로만 가는 원칙·RDS 전 백업·ledger 수동 복구 절차 추가.
- 검증(임시 MySQL 8.4.13, 제한 계정):
  - 빈 DB·기존 DB 각각 migration 2회 통과
  - 문장 2개짜리 003 → `003_two.sql: a migration must contain one DDL statement`로 거부, DB 변경 없음
  - 문법 오류 단일 003 → 1064 실패 후 테이블·ledger 흔적 없음, SQL 수정 뒤 재실행 즉시 적용
  - API unittest 41건 통과(37 → 41), crawler 6건 통과, skip 0
  - `npm run verify` exit 0, `git diff --check` 통과
- 검색 재측정(같은 서버, 20회): 80청크 median 143ms / max 173ms, 320청크(출처 4 × 상한 80) median 568ms / p95 595ms / max 609ms. 500ms 목표를 상한 규모에서 약 70ms 초과. 실제 수집 청크 수는 Bedrock 임베딩이 필요해 미측정(AWS 유보).
- 미검증: 실제 RDS 8.4.11, compose `api` 컨테이너 경로, 실제 공식 페이지 청크 수
- 재개: 김민세 검토 후 커밋·PR. 검색은 실제 청크 수 확인 후 500ms 초과 시 BLOB 전환 작업 제안

### 재개 지점

- Git: `feat/db-01-migrations` = origin/main f66ab27, 변경은 migrations.py·test_migrations.py·DEVELOPMENT.md·이 파일(미커밋)
- 재현: `docker run -d --name dondream-verify-mysql -p 127.0.0.1:13306:3306 -e MYSQL_ROOT_PASSWORD=verify-root-only -e MYSQL_DATABASE=campusfit_verify mysql:8.4` 후 위 표의 명령을 [개발 환경](../DEVELOPMENT.md#mysql-통합-검증) 절차로 실행
- 다음: 위 두 결정을 받은 뒤 해당 작업 하나 진행
