# 개발 가이드

## V14 · 2026-12-15 공식 문서와 상세 상담

검증 순서 — 012 마이그레이션, 수집기 문서 형식별 테스트와 재처리, API 계약·근거 테스트, 웹·AI 테스트, 실제 Gemini로 모바일·노트북 확인. 모의 응답과 실모델 측정은 구분한다.

로컬 MySQL에 `database/migrations/012_source_passages.sql`을 적용한다. Tesseract에 kor와 eng를 설치하고 `tesseract --list-langs`로 확인한다. 다음 수집 명령은 외부 공식 사이트에 접속하며 로컬 DB에 쓴다. 학교 동기화 없이 기존 공지만 처리하려면 campus 대신 `python -m dondream_crawler.passages`를 사용한다.

```bash
.venv/bin/python -m pip install -r services/crawler/requirements.txt
export PYTHONPATH=services/crawler/src:services/api/src
.venv/bin/python -m dondream_crawler.campus --local --facts
.venv/bin/python -m dondream_crawler.passages --providers
.venv/bin/python tooling/scripts/check-passages-local.py
```

403·429가 발생하면 해당 호스트 추가 요청을 중지한다. 빈 HTML, 판독 실패, 개인정보 제외, 문서 일부만 판독한 상태를 구분한다. OCR만으로 자격이나 수치를 확정하지 않는다. 공개 문서 원본 캐시는 기본 사용하지 않는다.

## 공통 시작

```bash
git status --short
npm ci
npm run verify
```

한 작업은 한 영역의 책임을 우선한다. 공통 계약을 바꾸면 해당 소비자의 테스트와 문서를 같은 변경 단위에서 갱신한다.

12월 7일 단독 작업은 `main`에서 마무리한다. 12월 8일부터 팀원은 최신 `main`에서 작업별 브랜치를 만들고 담당 경로를 수정한 후 PR로 통합한다.

## Web 개발

```bash
npm run dev
npm run test:web
npm run lint
npm run typecheck
```

- 화면: `apps/web/src/pages/`
- 자격 판정·혜택 모델: `apps/web/src/domain/`
- Web 공용 UI·API: `apps/web/src/shared/`
- 전역 토큰·스타일: `apps/web/src/styles/`
- 공개 runtime 설정: `apps/web/public/config.js`

HTML entry에는 React root와 script entry만 둔다. 화면 마크업과 상태를 HTML 파일에 중복하지 않는다.

## API 개발

```bash
python -m venv .venv
.venv/bin/pip install -r services/api/requirements.txt -r services/crawler/requirements.txt
cp services/api/.env.example services/api/.env
```

대화형 전체 흐름을 실행할 때는 아래 `AI explainer 개발` 절의 `tooling/local-api.py` 명령을 사용한다. 단독 `uvicorn`은 Lambda 설정이 없는 API 개발용이다.

- HTTP·schema: `src/dondream_api/api/`
- use case orchestration: `src/dondream_api/services/`
- 순수 규칙: `src/dondream_api/domain/`
- DB 접근: `src/dondream_api/repositories/`
- 환경 설정: `src/dondream_api/core/`

Route에서 SQL이나 추천 정렬을 직접 작성하지 않는다. Domain에는 FastAPI·AWS·DB import를 넣지 않는다.

## Database·로컬 통합

```bash
cp infrastructure/local/.env.example infrastructure/local/.env
docker compose --env-file infrastructure/local/.env -f infrastructure/local/compose.yaml up -d db
set -a
source services/api/.env
set +a
PYTHONPATH=services/api/src .venv/bin/python -m dondream_api.migrations
```

Gemini를 사용하는 실제 로컬 대화에서는 DB만 Docker로 띄우고 API는 호스트에서 `tooling/local-api.py`로 실행한다. Docker Compose의 API 컨테이너는 Gemini local bridge가 설정되지 않은 별도 통합 경로다. 재현 가능한 E2E는 아래에서 지정하는 호스트의 `LOCAL_AI_MODE=stub` 서버를 사용한다.

- schema 변경은 `database/migrations/`에 순번 파일로 추가한다.
- 초기 공식 catalog는 `database/seeds/`에서 idempotent하게 유지한다.
- 기존 migration 파일을 배포 후 수정하지 않고 새 migration을 추가한다.
- MySQL은 DDL을 문장마다 즉시 커밋하므로 롤백 migration을 두지 않는다. 003부터 파일 하나에 정확히 한 문장만 둔다. 빈 파일·주석뿐인 파일도 거부한다. 여러 컬럼 변경은 `ALTER TABLE t ADD ..., ADD ...`처럼 한 문장으로 합친다. 실행기는 DB 연결 전에 위반 파일을 거부한다. 한 문장은 원자적이라 실패하면 아무것도 남지 않으므로 SQL을 고쳐 다시 실행한다.
- 실행기는 `;`로 문장을 나눈다. 주석과 문자열 리터럴에 `;`를 쓰지 않고, 주석은 줄 단위 `--`만 쓴다(`/* */` 금지).
- 잘못 적용된 변경은 새 migration으로 바로잡는다. RDS 적용 전 빈 로컬 MySQL에서 migration 2회 통과를 확인하고 RDS 스냅샷 또는 `mysqldump` 백업을 만든다.
- 드문 예외로 DDL 커밋 직후 ledger 기록 전에 프로세스가 끊기면 재실행이 `already exists`로 멈춘다. 002는 실행기가 `benefit_contract` 제약 존재를 확인해 자동 복구한다. 003부터는 변경이 실제로 적용됐는지 `information_schema`로 확인한 뒤 해당 파일명과 SHA-256을 `schema_migrations`에 수동 기록하고 다시 실행한다.

## Crawler 개발

```bash
PYTHONPATH=services/crawler/src .venv/bin/python -m unittest discover -s services/crawler/tests
```

allowlist는 `services/crawler/src/dondream_crawler/sources.json`에서 관리한다. 새 source는 공식 URL, 연결할 benefit slug, 본문 추출 결과를 함께 검토한다.

## AI explainer 개발

```bash
npm run test:lambda
```

`services/ai-explainer`는 `AI_PROVIDER=gemini|bedrock` 설정으로 한 공급자만 호출한다. 기본은 Gemini이며 자동 fallback은 없다. `core.mjs`와 각 어댑터는 외부 모델 호출 없이 요청·응답 경계를 검증할 수 있다. Gemini는 서버 환경의 `GEMINI_API_KEY`와 선택 입력인 `GEMINI_MODEL_ID`(기본 `gemini-3.5-flash-lite`)를 사용한다. Bedrock 선택 시 `BEDROCK_MODEL_ID`와 기존 IAM 역할을 사용한다. 두 키/자격 설정을 Web에 전달하지 않는다.

실제 로컬 실행은 API·규칙·MySQL 흐름은 그대로 쓰고, AWS Lambda 대신 기존 Node Lambda handler를 로컬 프로세스에서 호출한다. 따라서 대화 해석·예시 답변·설명은 실제 Gemini를 사용한다. 키는 Google AI Studio에서 발급한 뒤 `services/ai-explainer/.env`에만 저장한다. 이 경로는 Gemini API 사용량을 발생시킬 수 있다.

```bash
cp services/api/.env.example services/api/.env
cp services/ai-explainer/.env.example services/ai-explainer/.env
chmod 600 services/api/.env services/ai-explainer/.env
# services/ai-explainer/.env의 GEMINI_API_KEY를 로컬에서 직접 입력한다.

# 로컬 MySQL을 켠 뒤 migration/seed 적용
set -a
source services/api/.env
set +a
PYTHONPATH=services/api/src .venv/bin/python -m dondream_api.migrations

# API 터미널
LOCAL_AI_MODE=gemini PYTHONPATH=services/api/src .venv/bin/python tooling/local-api.py

# Web 터미널: API 주소는 공개 설정 파일로 빌드 산출물에 기록한다.
npm run build
npm run config:web -- 'http://127.0.0.1:8010'
npm run preview --workspace @dondream/web -- --host 127.0.0.1 --port 4173
```

`services/api/.env`의 `DATABASE_URL`은 전용 로컬 MySQL을 가리켜야 하며 RDS 주소를 넣으면 로컬 서버가 시작되지 않는다. Web은 `.env`나 비밀값을 쓰지 않고 `apps/web/dist/config.js`에 API 주소만 둔다. `LOCAL_AI_MODE`의 기본은 `gemini`이며 키가 없으면 고정 응답으로 조용히 전환하지 않고 시작을 중단한다. 자동화·오프라인 E2E에서만 `LOCAL_AI_MODE=stub`을 명시한다. 로컬 임베딩은 AWS 호출을 막기 위해 결정론적 대역을 쓰므로 실제 Titan 의미 검색·공식 청크 적재와 결과가 같지는 않다.

## 환경 변수

- 실제 `.env`, AWS credential은 commit하지 않는다.
- Web runtime config에는 비밀을 넣지 않는다. 브라우저에 전달되는 값은 모두 공개로 간주한다.
- AWS 호출은 기존 SafeRole/InstanceProfile을 사용한다. DB 비밀번호는 Git 밖의 권한 600 환경 파일로 전달한다. MasterUserSecret 조회를 하지 않는다.

## 커밋·통합 검증

1. 담당 영역 테스트를 먼저 실행한다.
2. 루트에서 `npm run verify`를 실행한다.
3. Python 변경 시 API·crawler test와 compileall을 실행한다.
4. Docker 변경 시 compose config/build를 확인하고 AWS 실동작은 수동 배포 후 별도로 검증한다. GitHub Actions는 사용하지 않는다.
5. 실행하지 못한 검증은 이유와 필요한 환경을 진행 기록 또는 커밋 설명에 남긴다.

## 자연어 대화 개발

- `/api/chat` → `services/counseling.py` → `services/conversation.py`와 추천 서비스 → 모델 작성 및 문단 검증. AI 호출은 기존 Lambda에서 `AI_PROVIDER`로 선택한 한 공급자만 사용한다.
- `npm run test:lambda`와 API `test_chat.py`는 외부 모델 없이 잘못된 도구/조건과 확인 경계를 검증한다.
- 기본정보는 `POST /api/chat` action=onboard로 한 번 보낸다. 관심 query가 없으면 첫 대화 질문과 카탈로그 근거 예시를 반환하고, 입력/전체 탐색 뒤 현재 후보에 필요한 조건을 하나씩 묻는다. `continue`는 query를 확정하거나 현재 조건 하나를 unknown으로 건너뛰고 매번 규칙 재계산을 한다. `/api/onboarding/requirements`는 제거했다. 모델 질문 해석 실패는 fallback이며 예시 생성 실패는 배지 없이 계속한다. 둘 다 DB 503과 다르다.
- 운영에서 `apiBaseUrl` 미설정 시 연결 오류를 표시한다. 기본 정보 화면에서 시작해 오프라인 예시를 직접 선택할 수 있다. 자연어 이해 성공으로 간주하지 않는다.
- 게스트 원문·조건·토큰을 로그에 남기지 않는다. 새 env/서버/MCP 의존성은 없다.

### 예시 답변 설계와 구현 구분

현재 구현은 모델이 반환한 `question.suggestedReplies`를 배지로 표시하고, 선택하면 수정 가능한 입력 초안을 채운 뒤 `message`로 전송한다. 온보딩 값은 명시 입력이므로 모델 확인 없이 적용한다. 대화 중 서버가 물은 현재 질문의 명확한 직접 답은 검증 후 바로 반영하며, 그 외 프로필 변경은 단일 확인 카드로 확인한다. 생성 실패와 해석 실패는 구분한다. 로컬 API·Lambda 대역·브라우저 흐름은 검증했고, 실제 Gemini 측정 결과는 팀장 진행 기록의 V7 절에 있다. 실제 Bedrock 및 비용은 미검증이다.

### 고려대 세종 학과 조회와 지역 범위

온보딩 학교는 대학알리미의 고려대학교 세종캠퍼스 코드 `0000070`으로 고정한다. 학과 입력은 `GET /api/education/majors?q=...`를 호출하고, FastAPI가 한국대학교육협의회 `SchoolMajorInfoService/getSchoolMajorInfo`에 `schlId=0000070`, `schlKrnNm=고려대학교(세종)`을 전달한다. `DATA_GO_KR_SERVICE_KEY`는 API 서버의 `services/api/.env`에만 두고 `DATA_GO_KR_SURVEY_YEAR` 기본값은 `2025`다. 키가 없거나 검색에 실패해도 학과를 건너뛸 수 있다. 생년월일은 브라우저에서 나이로 변환하고 날짜 원문을 API·로그·저장소에 보내지 않는다.

거주 지역은 수집하지 않는다. 사용자가 질문에 서울 또는 세종을 명시하면 API가 해당 범위를 결정하고, 지역 표현이 없으면 전국 범위로 처리한다. 혜택 레코드의 DB/API 필드 `regions`에는 `national`, `seoul`, `sejong` 중 적용 범위를 기록한다. 추천·필요 조건 필터는 서버에서 계산한다. Vite 개발 서버는 빈 `apiBaseUrl`일 때 `/api`를 `127.0.0.1:8010`로 프록시한다. 정적 preview에서는 `npm run config:web -- http://127.0.0.1:8010`로 `dist/config.js`를 만들면 로컬 API를 연결할 수 있다. 배포 시에는 같은 명령에 배포 API 주소를 넣는다. API 주소가 빠져도 학과 입력은 활성 상태이며, 검색 시 연결 오류를 알려주고 선택을 건너뛸 수 있다. 새 서울·세종 사업을 추가할 때는 공식 출처·신청 URL과 함께 지역 태그를 검증하고, 서울·세종 밖의 지역 한정 사업은 추가하지 않는다.

Gemini REST 요청은 공식 [Interactions API](https://ai.google.dev/gemini-api/docs/get-started)와 [function calling](https://ai.google.dev/gemini-api/docs/function-calling) 형식을 사용한다. 로컬 테스트는 요청 필드·단일 함수 제한·응답 변환·선택 공급자만 호출하는지 검증하며 실제 Gemini API를 부르지 않는다.

## MySQL 통합 검증

전용 로컬 DB에만 TEST_DATABASE_URL을 지정한다. 운영 RDS를 테스트 대상으로 사용하지 않는다.

```bash
export DATABASE_URL='mysql://campusfit:local-only-password@localhost:3306/campusfit'
export TEST_DATABASE_URL="$DATABASE_URL"
export PYTHONPATH=services/api/src:services/crawler/src
.venv/bin/python -m dondream_api.migrations
.venv/bin/python -m dondream_api.migrations
.venv/bin/python -m unittest discover -s services/api/tests
.venv/bin/python -m unittest discover -s services/crawler/tests
.venv/bin/python tooling/scripts/export-catalog.py --check
```

MySQL 8.4, utf8mb4를 사용한다. DB_URL은 mysql 스킴, 원격은 DATABASE_SSL_CA 필수. DB 통합 테스트가 skip되면 검증 완료로 기록하지 않는다. schema_migrations의 체크섬으로 적용 이력을 관리하며 DDL의 자동 커밋에 유의한다. crawler 출처별 실패는 롤백한다. Docker가 없는 환경은 독립 로컬 MySQL 8.4 인스턴스를 사용해도 된다. 정확한 RDS 8.4.11 검증은 별도다.

## 로컬 브라우저 E2E

브라우저 검증 도구는 루트 `package.json`에 고정되어 있다. MySQL 통합 검증을 먼저 마친 뒤 실행한다.

```bash
npm ci
npx playwright install chromium
npm run build
```

별도 터미널에서 로컬 MySQL만 바라보는 API와 빌드 미리보기를 실행한다.

```bash
DATABASE_URL='mysql://campusfit:local-only-password@127.0.0.1:3306/campusfit' LOCAL_AI_MODE=stub PYTHONPATH=services/api/src .venv/bin/python tooling/local-api.py
npm run preview --workspace @dondream/web -- --host 127.0.0.1 --port 4173
```

`LOCAL_AI_MODE=stub PYTHONPATH=services/api/src .venv/bin/python tooling/local-api.py`로 loopback API를 실행하고 Web preview를 켠 뒤 다른 터미널에서 E2E를 실행한다. `npm run test:e2e:local`과 `npm run test:onboarding:local`은 같은 현재 계약을 검증한다: 기본정보 제출, 관심 질문/건너뛰기, 카탈로그 예시 선택, 지역 범위, 후보별 단일 조건 반복, 지속 추천 레일 또는 모바일 시트, 후속 대화, 학과 검색 성공/오류. 학과 응답은 브라우저에서 고정 fixture로 대체해 외부 API를 호출하지 않는다. 캡처는 기본적으로 `/tmp/dondream-onb05-evidence/`에 저장한다. 8010 포트를 이미 쓰고 있으면 API를 `LOCAL_API_PORT=8011`로 시작하고 실행 명령에 `API_ORIGIN=http://127.0.0.1:8011`를 지정한다. 두 E2E는 loopback API/DB만 사용하고 로컬 API의 AWS SDK 호출은 차단된다. E2E는 `npm run verify`에 포함되지 않으므로 실행 결과를 별도로 기록한다.

## CHAT-07 로컬 시연 (2026-12-13)

루프백 MySQL 전용 DATABASE_URL을 services/api/.env에 두고 services/ai-explainer/.env에 GEMINI_API_KEY와 GEMINI_MODEL_ID를 설정한다. 아래 명령은 API 의존성이 설치된 가상환경에서 루트 기준으로 실행한다. 마이그레이션은 로컬 개발 DB에서만 실행하며 기존 검토 시드를 갱신한다.

```sh
(cd services/api && PYTHONPATH=src python -m dondream_api.migrations)
LOCAL_AI_MODE=gemini PYTHONPATH=services/api/src python tooling/local-api.py
# 다른 터미널
npm run build && npm run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

127.0.0.1 또는 localhost의 4173 미리보기는 빌드 후에도 8010에 연결된다. 다른 포트는 config:web으로 덮어쓴다. 포트가 이미 사용 중이면 다른 프로세스를 종료하기 전에 실행 경로를 확인한다. 운영 빌드에는 배포용 config:web을 별도 적용한다. 로컬의 고정 검색 벡터는 실제 의미 검색 품질을 검증하지 않는다.

시연 예시로 서울 교통비 → K-패스가 뭐야? → 네 → 그거 신청하려면 뭘 준비해야 해? → 전자기기를 좀 싸게 사고 싶어 → 아까 그거 자격은? 순서로 입력한다. 8011에서 LOCAL_AI_MODE=stub으로 별도 실행하면 API_ORIGIN=http://127.0.0.1:8011 npm run test:e2e:local로 네 화면 폭을 검증할 수 있다.

정부24 외부 조회와 일괄 수집은 services/api/.env의 DATA_GO_KR_SERVICE_KEY(디코딩 키)를 사용한다. [행정안전부 대한민국 공공서비스 정보](https://www.data.go.kr/data/15113968/openapi.do) 활용 승인 후 설정한다. 학과 조회와 동일한 키를 사용한다. 키가 없을 때만 정부24에 기존 GOV24_SERVICE_KEY를 허용한다. 비어 있으면 DB 조회와 직접 방문 경로를 제공한다.

## DATA-10 로컬 수집 및 검색

API와 수집기 requirements를 설치한 동일한 가상환경에서 프로젝트 루트 기준으로 실행한다. services/api/.env의 DATABASE_URL은 로컬 전용이다. 기존 로컬 부트스트랩으로 007_official_details.sql까지 먼저 적용한다. --local은 환경 변수를 우선하며 loopback 이외의 DB를 거부한다.

- [복지로 중앙부처 복지서비스](https://www.data.go.kr/data/15083323/fileData.do) UTF-8 CSV를 저장소 밖에 저장한다. 20260819 파일 기준이다.
- [정부24 공공서비스 정보](https://www.data.go.kr/data/15113968/openapi.do)는 services/api/.env의 DATA_GO_KR_SERVICE_KEY를 사용한다.
- [복지로 중앙](https://www.data.go.kr/data/15090532/openapi.do), [복지로 지자체](https://www.data.go.kr/data/15108347/openapi.do), [LH](https://www.data.go.kr/data/15058530/openapi.do)는 각각 활용 승인 후 DATA_GO_KR_SERVICE_KEY를 사용한다. CSV는 중앙부처 API 불가 시에만 사용한다.
- [온통청년 OPEN API](https://www.youthcenter.go.kr/myPage/openapi)는 같은 파일의 YOUTH_CENTER_API_KEY를 사용한다. 서버 재시작은 정부24 실시간 조회에 필요하다.
- 요청 키, 다운로드 원본, 사용자 대화는 커밋하지 않는다. 수집 명령은 사용자 입력을 사용하지 않는다.

```sh
export PYTHONPATH=services/crawler/src
python -m dondream_crawler.imports bokjiro --local --csv /tmp/bokjiro.csv
python -m dondream_crawler.imports gov24 --local --pages 25
python -m dondream_crawler.imports central --local --pages 1
python -m dondream_crawler.imports local --local --pages 12
python -m dondream_crawler.imports lh --local --pages 2
python -m dondream_crawler.imports youth --local --pages 1
```

처음에는 --pages 1로 승인과 형식을 확인한다. 정부24는 500건씩 목록·상세를 ID로 결합하고 복지로는 중앙 500건, 지자체 50건 단위로 수집한다. 복지로 상세는 관련 키워드에 한정하며 429 이후 목록만 갱신한다. LH는 최근 60일 서울·세종의 청년 관련 임대 공고를 조회한다. --pages는 1~200의 상한이다. 출처와 외부 ID로 갱신하며 누락된 기존 레코드는 삭제하지 않는다. checked_at은 수집일이다. 과거 공고가 포함될 수 있다. 신청 URL·기간·자격·서류는 원문에서 별도 검토하고 기존 시드 및 계약 테스트를 거쳐야 추천으로 승격할 수 있다. 날짜 미상은 상시로 처리하지 않는다. 신규 지원구간은 [한국장학재단 공지](https://www.kosaf.go.kr/ko/notice.do?ctgrId1=0000000003&mode=view&page=1&seqNo=21521)를 참고하되 사업별 기준 검증 전에는 숫자로 환산하지 않는다.

추천 패널에서 ‘공식 자료에서 더 찾아보기’를 펼친 뒤 분야와 ‘공식 공고 조회’를 선택한다. 로컬 대역 8011과 미리보기 4173을 실행하고 python tooling/scripts/check-official-local.py 로 수집 DB 기반 30턴을 검증한다. CHECK_PUBLIC_DATA=1 CHECK_BOKJIRO=1 API_ORIGIN=http://127.0.0.1:8011 npm run test:e2e:local 로 공식 공고와 신청 방법 후속 대화를 검사한다.

## KU-02 · 학교 공지와 관심 알림 로컬 실행
루트에서 API·crawler requirements를 설치하고 로컬 MySQL의 DATABASE_URL을 services/api/.env에 둔다. 위 로컬 DB 설정을 적용한 뒤 실행한다. RSS에는 별도 키가 필요 없다. Gemini 키는 services/ai-explainer/.env에만 둔다.

```sh
(cd services/api && PYTHONPATH=src ../../.venv/bin/python -m dondream_api.migrations)
PYTHONPATH=services/crawler/src .venv/bin/python -m dondream_crawler.campus --local --full
PYTHONPATH=services/crawler/src .venv/bin/python -m dondream_crawler.campus --local
LOCAL_AI_MODE=gemini LOCAL_API_PORT=8010 PYTHONPATH=services/api/src .venv/bin/python tooling/local-api.py
```

첫 적재는 각 RSS에서 최대 3,000행을 요청한다. 2026-12-13 학교 659 게시판 1,812건, 환경시스템공학과 91건, 반도체 사업단 21건의 본문과 첨부 링크 2,426개를 확인했다. 후자의 두 곳은 장학·인턴십·지원 관련 제목만 보관한다. 이미지와 첨부 문서 내용은 추출하지 않는다. 일일 실행은 --full 없이 최근 100행과 미완료 상세, 최근 90일의 본문 변경을 확인한다. 이전 게시글 삭제나 90일보다 오래된 본문 수정은 자동 감지 범위 밖이다.

브라우저 회귀 검증은 정적 preview 4173과 별도 LOCAL_AI_MODE=stub LOCAL_API_PORT=8011로 실행한다. 2026년 12월 모집 데이터 기준이며 회차가 변경되면 원문 검토 후 002_scholarships.sql과 테스트 기대 날짜를 함께 갱신한다.

```sh
python3 tooling/scripts/check-counseling-local.py
node tooling/scripts/check-campus-local.cjs
CHECK_PUBLIC_DATA=1 API_ORIGIN=http://127.0.0.1:8011 npm run test:e2e:local
```

3분 체험은 ‘소득 분위 제약 없이 성적만 높은 학생이 받을 수 있는 장학금 있어?’ → ‘이공계 우수 장학금도 있다던데’ → ‘지금 신청은 불가능하지?’ → 관심 추가 → 알림 미리보기 → ‘응 찾아줘’ → ‘첫 번째 신청 방법’으로 진행한다. 미래로장학금을 등록하면 관련 국가장학금 접수 기간 중에는 실제 선행 신청 안내도 확인할 수 있다. 가상 시각이나 연락처를 사용하지 않는다. 공용 기기는 관심 탭에서 기록을 모두 지운다.

## V7 · 대화 검증

로컬 MySQL과 4173 미리보기는 위와 같다. 실제 대화는 8010의 Gemini 브리지를 사용한다. 별도 8011 대역은 브라우저 회귀 검사용이며 생성 문장 품질을 평가하지 않는다. 두 서버는 각각 별도 터미널에서 시작한다. 아래 Python은 API 가상환경 기준이다.

```sh
LOCAL_AI_MODE=gemini LOCAL_API_PORT=8010 PYTHONPATH=services/api/src python tooling/local-api.py
LOCAL_AI_MODE=stub LOCAL_API_PORT=8011 PYTHONPATH=services/api/src python tooling/local-api.py

npm run verify
python tooling/scripts/check-counseling-local.py
python tooling/scripts/check-v7-local.py --stub
node tooling/scripts/check-v7-ui.cjs
node tooling/scripts/check-campus-local.cjs
CHECK_PUBLIC_DATA=1 CHECK_BOKJIRO=1 API_ORIGIN=http://127.0.0.1:8011 npm run test:e2e:local
```

실제 Gemini 품질 확인은 `python tooling/scripts/check-v7-local.py`로 실행한다. 합성 질문 15개를 외부 모델에 보내며 비용과 호출 제한이 적용된다. 실패 횟수와 전체 요청의 p50, p95를 초 단위로 출력한다. 생성 여부와 문단·출처 대응을 자동 확인하며 설명의 의미와 사실성은 사람이 원문과 대조한다. 같은 질문으로 재시도할 때 브라우저는 마지막으로 성공한 상태를 전송한다.

## V8 · 주제 전환과 공식 원문 검색

위 V7 절차로 로컬 MySQL, 8011 대역과 4173 미리보기를 실행한다. 다음 검사는 외부 모델을 호출하지 않는다.

```sh
python tooling/scripts/check-v8-matrix.py
python tooling/scripts/check-v8-local.py
node tooling/scripts/check-v8-ui.cjs
```

실제 Gemini 검증은 8010 서버에서 `LIVE_PAUSE_SECONDS=7 python tooling/scripts/check-v8-local.py --live`로 진행한다. 합성 30개 상담을 순서대로 보내며 실제 비용이 발생한다. 뒤에 `2,21,23`처럼 번호를 붙여 일부만 재현할 수 있다. 생성 성공, 인용 ID, 활성 주제를 검사한다. 실제 답변의 의미와 원문 일치 여부는 별도로 검토한다.

보충 검색을 사용하려면 로컬 `services/api/.env`에 `WEB_SEARCH_ENABLED=true`와 `TAVILY_API_KEY`를 설정하고 8010 서버를 재시작한다. 키는 API 서버에서만 읽는다. 8011은 항상 외부 검색을 끈다. 외부 검색도 비용이 발생할 수 있다. “이공계 장학금 다음 모집은 언제야?”처럼 모집 시점을 묻고 네트워크 응답의 searchStatus와 evidence에 해당 학교의 공식 원문이 있는지 확인한다. 결과가 없으면 empty, 통신 실패 시 unavailable이며 기존 후보와 출처가 유지되어야 한다.

## V9 · 교환학생과 세부 주제 탐색

저장소 루트에서 가상환경을 활성화하고 로컬 MySQL을 준비한다. 아래 수집 명령은 공식 사이트에 접속하고 로컬 DB에 쓴다. 기존 적재본이 있으면 생략한다. 두 번째 명령은 Titan을 호출하지 않는다.

```sh
PYTHONPATH=services/crawler/src python -m dondream_crawler.campus --local --programs-only --full
PYTHONPATH=services/crawler/src python -m dondream_crawler.main --local-text
```

V7 절차대로 8011 테스트 서버와 4173 미리보기를 실행하고 다음을 확인한다.

```sh
python3 tooling/scripts/check-v9-local.py
V9=1 EVIDENCE_DIR=/tmp/v9 node tooling/scripts/check-v8-ui.cjs
```

8010에서 Gemini와 공식 검색을 활성화한 경우에만 별도로 `python3 tooling/scripts/check-v9-live.py --live`를 실행한다. 30개 독립 질문에 외부 호출 비용이 발생한다. 429 발생 시 연속 재실행을 피한다. 개별 재시도는 일괄 성공률에 합산하지 않는다.

## V10 · 로컬 공고 재처리와 품질 확인

로컬 MySQL을 먼저 실행하고 services/api/.env의 DATABASE_URL이 루프백인지 확인한다. 저장소 루트의 가상환경에서 다음 순서로 진행한다. bootstrap_database는 기존 프로젝트의 마이그레이션 및 시드 절차를 사용한다.

```sh
python -m pip install -r services/crawler/requirements.txt
PYTHONPATH=services/api/src python -c "import runpy; runpy.run_path('tooling/local-api.py'); from dondream_api.migrations import bootstrap_database; bootstrap_database()"
PYTHONPATH=services/crawler/src python -m dondream_crawler.campus --local --board software
PYTHONPATH=services/crawler/src python -m dondream_crawler.notice_facts
python tooling/scripts/check-v10-local.py
V10=1 EVIDENCE_DIR=/tmp/ten node tooling/scripts/check-v8-ui.cjs
```

수집 명령은 학교 공식 사이트에 접근한다. 010 마이그레이션 후 실행하며 공고가 갱신될 때마다 notice_facts를 실행한다. 이미 처리한 원문은 건너뛰고 --refresh는 최근 365일을 다시 읽는다. 403·429는 해당 호스트 요청을 멈춘다. 첨부는 8MB 이하, PDF 앞 8쪽, HWP 미리보기, DOCX 본문을 대상으로 한다. 스캔본 OCR과 암호화 문서는 지원하지 않는다.

품질 검사 200건은 로컬 DB와 모델 대역을 사용한다. UI 검사는 8011 대역과 4173 미리보기가 필요하며 학과 검색 응답은 고정한다. 실제 Gemini 검사의 대용으로 집계하지 않는다.
