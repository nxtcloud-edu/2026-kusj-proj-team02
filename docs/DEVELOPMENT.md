# 개발 가이드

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
cd services/api
PYTHONPATH=src ../../.venv/bin/uvicorn dondream_api.main:app --reload
```

- HTTP·schema: `src/dondream_api/api/`
- use case orchestration: `src/dondream_api/services/`
- 순수 규칙: `src/dondream_api/domain/`
- DB 접근: `src/dondream_api/repositories/`
- 환경 설정: `src/dondream_api/core/`

Route에서 SQL이나 추천 정렬을 직접 작성하지 않는다. Domain에는 FastAPI·AWS·DB import를 넣지 않는다.

## Database·로컬 통합

```bash
cp infrastructure/local/.env.example infrastructure/local/.env
docker compose --env-file infrastructure/local/.env -f infrastructure/local/compose.yaml up -d --build
docker compose -f infrastructure/local/compose.yaml exec api python -m dondream_api.migrations
```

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

`services/ai-explainer`는 `AI_PROVIDER=gemini|bedrock` 설정으로 한 공급자만 호출한다. 기본은 Gemini이며 자동 fallback은 없다. `core.mjs`와 각 어댑터는 외부 모델 호출 없이 요청·응답 경계를 검증할 수 있다. Gemini는 서버 환경의 `GEMINI_API_KEY`와 선택 입력인 `GEMINI_MODEL_ID`(기본 `gemini-3.8-flash`)를 사용하고, Bedrock 선택 시 `BEDROCK_MODEL_ID`와 기존 IAM 역할을 사용한다. 두 키/자격 설정을 Web에 전달하지 않는다.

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

- `/api/chat` → `services/conversation.py` → 기존 추천 서비스. AI 호출은 기존 Lambda에서 `AI_PROVIDER`로 선택한 한 공급자만 사용한다.
- `npm run test:lambda`와 API `test_chat.py`는 외부 모델 없이 잘못된 도구/조건과 확인 경계를 검증한다.
- 모델 없이 API의 action=continue/confirm으로 현재 질문의 입력·확인 흐름을 검증할 수 있다. 별도 선택형 UI는 없다. 모델 호출 실패는 fallback이며 DB 503과 다르다.
- `apiBaseUrl` 미설정은 명시적 오프라인 시연이다. 자연어 이해 성공으로 간주하지 않는다.
- 게스트 원문·조건·토큰을 로그에 남기지 않는다. 새 env/서버/MCP 의존성은 없다.

### 예시 답변 설계와 구현 구분

현재 구현은 모델이 반환한 `question.suggestedReplies`를 배지로 표시하고, 선택하면 수정 가능한 입력 초안을 채운 뒤 `message`로 전송한다. 서버는 근거·허용 값·질문 문맥을 검증하며 조건을 즉시 적용하지 않는다. 생성 실패와 해석 실패는 구분한다. 로컬 API·Lambda 대역·브라우저 흐름은 검증했고, 실제 선택 공급자의 품질·지연·비용은 미검증이다.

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
DATABASE_URL='mysql://campusfit:local-only-password@127.0.0.1:3306/campusfit' PYTHONPATH=services/api/src .venv/bin/python tooling/local-api.py
npm run preview --workspace @dondream/web -- --host 127.0.0.1 --port 4173
```

저장소 루트에서 `npm run test:e2e:local`을 실행하면 390/768/1440px의 질문·예시 배지·추천·상세·필터·오류·오프라인 흐름과 axe 접근성 검사를 수행한다. `tooling/local-api.py`는 loopback DB 외의 주소를 거부하고 AWS SDK 호출을 차단하며 모델·임베딩을 결정론적 대역으로 처리한다. E2E는 `npm run verify`에 포함되지 않으므로 실행 결과를 별도로 기록한다.
