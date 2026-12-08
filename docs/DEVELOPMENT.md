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
- Web 공용 UI·API·인증: `apps/web/src/shared/`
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

- HTTP·인증·schema: `src/dondream_api/api/`
- use case orchestration: `src/dondream_api/services/`
- 순수 규칙: `src/dondream_api/domain/`
- DB 접근: `src/dondream_api/repositories/`
- 환경 설정: `src/dondream_api/core/`

Route에서 SQL이나 추천 정렬을 직접 작성하지 않는다. Domain에는 FastAPI·AWS·DB import를 넣지 않는다.

## Database·로컬 통합

```bash
cp infrastructure/local/.env.example infrastructure/local/.env
docker compose --env-file infrastructure/local/.env -f infrastructure/local/compose.yaml up --build
```

- schema 변경은 `database/migrations/`에 순번 파일로 추가한다.
- 초기 공식 catalog는 `database/seeds/`에서 idempotent하게 유지한다.
- 기존 migration 파일을 배포 후 수정하지 않고 새 migration을 추가한다.

## Crawler 개발

```bash
PYTHONPATH=services/crawler/src .venv/bin/python -m unittest discover -s services/crawler/tests
```

allowlist는 `services/crawler/src/dondream_crawler/sources.json`에서 관리한다. 새 source는 공식 URL, 연결할 benefit slug, 본문 추출 결과를 함께 검토한다.

## AI explainer 개발

```bash
npm run test:lambda
```

`services/ai-explainer/src/core.mjs`는 AWS 호출 없이 검증 가능한 prompt·payload 경계다. Handler는 Bedrock 호출만 담당한다.

## 환경 변수

- 실제 `.env`, `terraform.tfvars`, AWS credential은 commit하지 않는다.
- Web runtime config에는 비밀을 넣지 않는다. 브라우저에 전달되는 값은 모두 공개로 간주한다.
- AWS 배포 값은 GitHub repository variables와 secret, Secrets Manager로 분리한다.

## 커밋·통합 검증

1. 담당 영역 테스트를 먼저 실행한다.
2. 루트에서 `npm run verify`를 실행한다.
3. Python 변경 시 API·crawler test와 compileall을 실행한다.
4. Docker·Terraform 변경 시 해당 도구의 config/build/validate 결과를 남긴다.
5. 실행하지 못한 검증은 이유와 필요한 환경을 진행 기록 또는 커밋 설명에 남긴다.

## 자연어 대화 개발

- `/api/chat` → `services/conversation.py` → 기존 추천 서비스. Bedrock 호출만 기존 Lambda에 둔다.
- `npm run test:lambda`와 API `test_chat.py`는 외부 모델 없이 잘못된 도구/조건과 확인 경계를 검증한다.
- 모델 없이 API의 action=continue/confirm으로 선택형 흐름을 확인할 수 있다. 모델 호출 실패는 fallback이며 DB 503과 다르다.
- `apiBaseUrl` 미설정은 명시적 오프라인 시연이다. 자연어 이해 성공으로 간주하지 않는다.
- 게스트 원문·조건·토큰을 로그에 남기지 않는다. 새 env/서버/MCP 의존성은 없다.

### 예시 답변 설계와 구현 구분

현재 continue 기반 구조화 입력은 CHAT-01 구현 이력이다. 최신 설계는 모델이 반환한 question.suggestedReplies를 배지로 선택해 입력 초안을 채운 뒤 message로 전송한다. CHAT-04는 생성 실패/해석 실패를 구분하고, API 계약·클라이언트·Lambda fixture를 함께 검증한다. 새 배지의 실제 동작은 Lambda·API·Web 테스트와 브라우저 검증으로 확인한다.
