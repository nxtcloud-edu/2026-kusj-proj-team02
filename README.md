# 돈드림

Korea University Sejong AI Team Project — Team 02. 기준 저장소: [nxtcloud-edu/2026-kusj-proj-team02](https://github.com/nxtcloud-edu/2026-kusj-proj-team02).

공식 기관의 대학생 지원금·혜택 정보를 수집하고, 사용자의 조건과 자연어 관심사를 함께 반영해 신청 후보와 근거를 보여주는 서비스입니다. 공개 브랜드는 한글 **돈드림**만 사용합니다.

대화는 자유로운 관심사·조건 입력으로 시작하고, 모델이 추출한 조건을 사용자가 확인합니다. 서버는 전체 활성 혜택의 규칙을 모아 필요한 정보만 한 번씩 묻고, 답변이 끝나면 추천 목록과 근거를 반환합니다. [대화 API](docs/API.md)와 [피그마 검토 흐름](docs/SCREEN_DESIGN_BRIEF.md#대화형-혜택-탐색-변경-계획)을 기준으로 하며 DES-05 승인을 마쳤으며 React 대화 화면 연결은 프론트 작업에서 진행합니다.

## 기술 구성

| 영역 | 기술 | 책임 |
|---|---|---|
| Web | React 19, TypeScript, Vite | 소개·체험 UI, 게스트 판정 fallback, Cognito PKCE, API 호출 |
| API | Python 3.12, FastAPI | HTTP 계약, 인증, 추천 use case, RDS·Lambda 연동 |
| Crawler | Python, BeautifulSoup, Bedrock Embeddings | 공식 allowlist 수집, 정제·청크·임베딩 |
| AI explainer | Lambda Node.js, Amazon Bedrock | 규칙·검색 근거를 벗어나지 않는 설명 생성 |
| Database | PostgreSQL 16, pgvector | 혜택·규칙·원문·벡터·선택적 사용자 프로필 |
| Infrastructure | Docker Compose, Terraform, GitHub Actions | 로컬 실행, AWS 리소스, 검증·배포 |

런타임 흐름과 소스 경계는 [아키텍처](docs/ARCHITECTURE.md), 구조 변경 근거는 [리포지토리 아키텍처](docs/REPOSITORY_ARCHITECTURE.md), 팀 개발 방법은 [개발 가이드](docs/DEVELOPMENT.md), HTTP 계약은 [API 명세](docs/API.md), AWS 절차는 [배포 문서](docs/DEPLOYMENT.md)를 확인하세요.

Figma 없이 UI를 구현하려면 [로컬 디자인 구현 팩](docs/design/README.md)을 먼저 읽으세요. 화면 PNG 39개, 오프라인 갤러리, 반응형·상호작용·API 연결 기준을 포함합니다.

## 빠른 시작

### Web

```bash
npm ci
npm run dev
```

`http://localhost:5173/`과 `http://localhost:5173/app/`을 엽니다. API 설정이 비어 있으면 `apps/web/src/domain/benefits/catalog.json`의 공식 데이터 4건으로 오프라인 시연 모드가 동작합니다.

프로덕션 빌드 확인:

```bash
npm run build
npm run preview
```

### PostgreSQL + API

```bash
cp infrastructure/local/.env.example infrastructure/local/.env
docker compose --env-file infrastructure/local/.env -f infrastructure/local/compose.yaml up --build
```

API는 `http://localhost:8000`, Swagger UI는 demo mode에서 `http://localhost:8000/docs`입니다. Web이 로컬 API를 사용하려면 `apps/web/public/config.js`의 `apiBaseUrl`을 `http://localhost:8000`으로 설정합니다.

## 검증

```bash
npm run verify

python -m venv .venv
.venv/bin/pip install -r services/api/requirements.txt -r services/crawler/requirements.txt
PYTHONPATH=services/api/src:services/crawler/src \
  .venv/bin/python -m unittest discover -s services/api/tests
PYTHONPATH=services/api/src:services/crawler/src \
  .venv/bin/python -m unittest discover -s services/crawler/tests
```

Docker와 Terraform이 설치된 환경에서는 다음도 확인합니다.

```bash
docker compose -f infrastructure/local/compose.yaml config
docker build -f infrastructure/docker/api.Dockerfile .
terraform fmt -check -recursive infrastructure/aws/terraform
terraform -chdir=infrastructure/aws/terraform init -backend=false
terraform -chdir=infrastructure/aws/terraform validate
```

## 저장소 구조

```text
apps/web/                       React 정적 웹 애플리케이션
services/api/                   FastAPI와 추천 application service
services/crawler/               공식 출처 수집 서비스
services/ai-explainer/          Lambda·Bedrock 설명 서비스
database/migrations/            PostgreSQL 스키마 변경
database/seeds/                 검증된 초기 혜택 데이터
infrastructure/local/           Docker Compose 로컬 실행 환경
infrastructure/docker/          컨테이너 이미지 정의
infrastructure/aws/terraform/   AWS 리소스와 EC2 운영 설정
tooling/scripts/                저장소 검증·빌드 보조 스크립트
.github/workflows/              CI/CD 진입점
docs/                           설계·개발·API·운영 문서
```

언어가 다른 Web과 Python 서비스를 억지로 하나의 공용 패키지에 결합하지 않습니다. Web 내부 공용 UI·API·인증 코드는 `apps/web/src/shared/`에 두며, 서비스 간 계약은 HTTP 스키마와 계약 테스트로 검증합니다.

## 데이터 원칙

- `services/crawler/src/dondream_crawler/sources.json`의 공식 URL allowlist만 수집합니다.
- pgvector는 공식 원문 검색, AI는 자연어 의도·조건 추출과 근거 선택에 사용하며 자격 판정은 결정론적 규칙으로 수행합니다.
- 불명확한 입력은 추정하지 않고 `확인 필요`로 표시합니다.
- 게스트 입력은 저장하지 않으며 인증된 사용자의 프로필만 명시된 API 흐름에서 저장합니다.
- 클라이언트 코드와 저장소에 AWS 자격 증명·API 키를 넣지 않습니다.

Terraform은 EC2, ALB, RDS 등 과금 리소스를 생성합니다. 적용 전 plan과 비용을 확인하고 발표 후 정리 절차를 수행하세요.

### 현재 대화 구조

React → `/api/chat` → FastAPI 대화 제어 → 기존 추천 엔진. 자연어 해석은 기존 Lambda/Bedrock의 제한된 도구 호출 1회로 처리합니다. 모델은 조건·의도를 제안하고 서버가 검증·실행합니다. MCP 서버·별도 에이전트 프레임워크는 추가하지 않습니다. [설계](docs/ARCHITECTURE.md) · [대화 계약](docs/API.md)

질문별 예시 답변 배지는 CHAT-04로 구현했습니다. 모델이 공식 자료·검토된 규칙에 근거한 후보를 생성하고 서버가 검증하며, 사용자는 배지를 선택해 수정/전송하거나 직접 답합니다. 실제 Bedrock 품질·지연·비용 검증은 CHAT-02 범위입니다. [승인 계약](docs/API.md)과 구현 경계를 확인하세요.
