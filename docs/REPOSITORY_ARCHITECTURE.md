# 리포지토리 아키텍처

기준일: 2026-12-07

이 문서는 돈드림의 소스 경계와 파일 배치 원칙을 정의한다. 런타임 AWS 흐름은 `docs/ARCHITECTURE.md`에서 다룬다.

## 1. 분석 결과

### 관찰된 문제

| 문제 | 기존 근거 | 영향 |
|---|---|---|
| 최상위 책임 혼재 | `src/`, `backend/`, `crawler/`, `lambda/`, `infra/`, `scripts/`가 같은 깊이 | 담당 영역과 배포 단위를 한눈에 구분하기 어려움 |
| 프론트 설정의 루트 점유 | Vite·Vitest·TypeScript·ESLint와 React 의존성이 모두 루트 | 루트가 Web 애플리케이션처럼 보이고 다른 서비스의 독립성이 약함 |
| 백엔드 계층 혼재 | FastAPI route가 DB 조회, 규칙 판정, 벡터 검색, 저장을 직접 조합 | HTTP·비즈니스·데이터 접근 변경 영향이 `main.py`에 집중 |
| 서비스 간 구현 결합 | crawler가 API의 비공개 DB URL 함수에 의존 | crawler를 별도로 실행·테스트하기 어려움 |
| DB 변경과 초기 데이터 혼재 | `database/*.sql`을 파일명 순서로 모두 실행 | migration과 seed의 목적·운영 정책이 불명확 |
| 인프라 경로 직접 결합 | Dockerfile·Terraform·Actions가 루트의 여러 폴더를 직접 참조 | 파일 이동 시 배포 경로가 쉽게 깨짐 |
| 환경 설정 위치 불명확 | API `.env`, Compose 변수, Web runtime config가 문서상 분리되지 않음 | 비밀값과 공개 런타임 설정을 혼동할 위험 |
| 테스트 경계 불명확 | Web·Python·Lambda 테스트가 서로 다른 루트에 흩어짐 | 영역별 검증 명령과 책임자가 모호함 |

### 제거·정리한 항목

- 생성 산출물인 `__pycache__`와 기존 루트 `dist/`를 제거했다. 새 Web 산출물은 `apps/web/dist/`에만 생성하고 모두 `.gitignore`로 제외한다.
- 레거시 최상위 경로 `src/`, `backend/`, `crawler/`, `lambda/`, `infra/`, `app/`, `assets/`, `public/`, `scripts/`, `tests/`를 제거했다.
- crawler가 API 내부 구현을 import하던 의존성을 제거했다.
- 루트의 Web 전용 설정과 의존성을 `apps/web/` workspace로 이동했다.

## 2. 변경 전·후

### 변경 전

```text
app/                 Web 보조 entry
assets/              Web CSS
src/                 React UI·도메인·API·인증
tests/               Web 규칙 테스트
backend/             FastAPI·DB·규칙·테스트·Dockerfile
crawler/             수집기·테스트
lambda/ai/           Lambda 코드
database/            schema와 seed가 같은 폴더
infra/               Terraform과 EC2 user-data
scripts/             Web·저장소 도구 혼재
docker-compose.yml   로컬 인프라
```

### 변경 후

```text
apps/
└── web/
    ├── app/                         /app/ HTML entry
    ├── public/                      공개 runtime config
    ├── src/
    │   ├── pages/                   화면·화면 상태
    │   ├── domain/                  혜택 모델·결정론적 판정
    │   ├── shared/                  Web 공용 UI·API·인증
    │   └── styles/                  전역 디자인 토큰·스타일
    └── tests/                       공통 테스트 setup
services/
├── api/
│   ├── src/dondream_api/
│   │   ├── api/                     HTTP route·schema·auth dependency
│   │   ├── services/                추천·AI application use case
│   │   ├── domain/                  순수 자격 판정 규칙
│   │   ├── repositories/            PostgreSQL adapter
│   │   └── core/                    환경 설정
│   └── tests/
├── crawler/
│   ├── src/dondream_crawler/        수집 runtime·본문 처리·allowlist
│   └── tests/
└── ai-explainer/
    ├── src/                          Lambda handler·prompt core
    └── tests/
database/
├── migrations/                      스키마 변경
└── seeds/                           검증된 초기 혜택
infrastructure/
├── local/                           Compose·로컬 변수 예시
├── docker/                          컨테이너 빌드 정의
└── aws/terraform/                   AWS 리소스·EC2 운영 설정
tooling/scripts/                      저장소 수준 검사·runtime config 생성
.github/workflows/                    CI/CD 진입점
docs/                                 제품·설계·개발·운영 문서
```

## 3. 의존성 규칙

```mermaid
flowchart TD
    Web["apps/web"] --> API["services/api HTTP"]
    API --> UseCase["API services"]
    UseCase --> Domain["API domain"]
    UseCase --> Repo["API repositories"]
    Repo --> DB["database"]
    API --> Lambda["services/ai-explainer"]
    Crawler["services/crawler"] --> DB
    Infra["infrastructure"] --> Web
    Infra --> API
    Infra --> Crawler
    Infra --> Lambda
```

- Web은 Python 구현을 import하지 않고 HTTP 계약만 사용한다.
- API route는 repository를 직접 조합하지 않고 application service를 호출한다.
- API domain은 FastAPI, boto3, psycopg에 의존하지 않는다.
- API와 crawler는 서로의 구현을 import하지 않는다. 둘 다 환경 변수로 DB 연결 정보를 받는다.
- crawler 원문과 벡터는 판정 규칙을 자동 변경하지 않는다.
- AI explainer는 API가 전달한 판정·근거를 설명하며 상태를 변경하지 않는다.
- Infrastructure는 애플리케이션을 배치·실행하지만 애플리케이션이 Terraform이나 Compose에 의존하지 않는다.

## 4. Shared 결정

별도 최상위 `shared/` 패키지는 만들지 않았다. 현재 Web은 TypeScript, API·crawler는 Python, Lambda는 Node.js이므로 공용 코드를 직접 공유하면 빌드와 배포 결합도가 더 커진다.

- Web 내부 공유: `apps/web/src/shared/`
- Web↔API 계약: Pydantic schema, TypeScript type, `test_catalog_contract.py`
- API↔DB 계약: repository와 PostgreSQL 통합 테스트
- 여러 서비스가 실제로 같은 생성 계약을 소비하게 되면 OpenAPI 기반 생성 패키지를 검토한다.

## 5. 환경 설정 경계

| 설정 | 위치 | 비밀 포함 여부 |
|---|---|---|
| Web 로컬·기본 runtime config | `apps/web/public/config.js` | 비밀 금지 |
| 배포 Web runtime config | `apps/web/dist/config.js` | 공개 API/Cognito 식별자만 |
| API 직접 실행 예시 | `services/api/.env.example` | 실제 값은 `.env`, commit 금지 |
| Crawler 직접 실행 예시 | `services/crawler/.env.example` | 실제 값은 `.env`, commit 금지 |
| Compose 로컬 변수 | `infrastructure/local/.env.example` | 개발 전용 값만 예시 |
| AWS 비밀 | Secrets Manager·GitHub secret | 저장소에 저장 금지 |
| Terraform 비밀 입력 | `terraform.tfvars` 또는 환경 | commit 금지 |

## 6. 이동 매핑

| 이전 | 현재 | 이유 |
|---|---|---|
| `src/`, `app/`, `assets/`, `public/` | `apps/web/` | Web 빌드·코드·테스트 응집 |
| `backend/app/` | `services/api/src/dondream_api/` | Python package와 계층 경계 명시 |
| `crawler/` | `services/crawler/` | 독립 실행 서비스로 분리 |
| `lambda/ai/` | `services/ai-explainer/` | Lambda도 애플리케이션 서비스로 취급 |
| `database/*.sql` | `database/migrations/`, `database/seeds/` | 변경과 초기 데이터 목적 분리 |
| `docker-compose.yml`, `backend/Dockerfile` | `infrastructure/local/`, `infrastructure/docker/` | 실행 환경 책임 집중 |
| `infra/` | `infrastructure/aws/terraform/` | Infrastructure 아래 AWS 계층화 |
| `scripts/` | `tooling/scripts/` | 제품 코드와 저장소 도구 분리 |

## 7. 검증 경계

- `npm run verify`: Web lint·typecheck·unit/component test·build, Lambda test, 구조·데이터·skill 검사
- API unit/contract test: 자격 규칙, Web catalog 호환, health route
- crawler unit test: 본문 정제·청크
- PostgreSQL integration test: CI의 pgvector 서비스에 migration·seed를 적용한 뒤 catalog 조회
- Docker: CI에서 API image build
- Terraform: CI에서 fmt/init/validate

실 AWS `plan/apply`, Cognito 로그인, Bedrock 호출, crawler 실수집은 계정 권한과 과금 리소스가 필요하므로 별도 라이브 검증 대상으로 유지한다.

## 자연어 대화의 최소 배치

- `services/api/src/dondream_api/domain/conversation.py`: 제한된 상태·요청·모델 의도 타입. AWS/DB/HTTP 의존성 없음.
- `services/api/src/dondream_api/services/conversation.py`: 검증·조건 확인·동작 분기. 기존 recommendations를 호출한다.
- `services/api/src/dondream_api/api/routes.py`, `schemas.py`: `/api/chat`와 공개 응답 계약.
- `services/ai-explainer/src/conversation.mjs`: `interpret_turn` 정의/프롬프트와 단일 도구 응답 추출. 기존 Lambda 배포 사용.
- `apps/web/src/pages/assessment/chatModel.ts`: 화면 라벨·선택지·명시적 오프라인 어댑터. 온라인 자연어 해석은 서버만 수행한다.
- `AppPage.tsx`: 메시지·확인 카드·선택형 복구·탭 상태. 기존 ConversationResults/AccountView/Panel 재사용.

별도 agent 런타임·MCP 서비스·범용 도구 레지스트리·shared 패키지는 만들지 않는다. API → services → domain/repositories 방향을 유지한다.

### 예시 답변 배지의 변경 경계 (CHAT-04 예정)

새 폴더·서비스를 만들지 않는다. 기존 Lambda의 suggest_answers → API services의 근거/후보 검증 → question.suggestedReplies → AppPage의 배지·입력 초안 상태로 연결한다. 질문 선정과 판정은 기존 서버 서비스에 유지한다. 현재 선택형 복구 UI는 별도 모드를 없애고 예시 선택/직접 입력으로 교체한다. 상세 계약은 [API.md](API.md)를 따른다.
