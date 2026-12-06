# 돈드림

공식 기관의 대학생 지원금·혜택 정보를 자동 수집하고, 사용자의 조건과 자연어 관심사를 함께 반영해 신청 후보와 근거를 보여주는 서비스입니다.

서비스 이름은 한글 **돈드림**으로만 표기합니다. 영문명이나 로마자 표기는 별도 브랜드명으로 사용하지 않습니다.

## 핵심 흐름

1. 로그인하거나 게스트 시연 모드로 시작합니다.
2. 학적·나이·학자금 지원구간 등 최소 조건과 찾고 싶은 혜택을 입력합니다.
3. 구조화된 자격 규칙이 `지원 가능 / 확인 필요 / 지원 어려움`을 판정합니다.
4. pgvector가 크롤링된 공식 원문에서 자연어 질의와 가까운 근거를 검색합니다.
5. Lambda가 Amazon Bedrock을 호출해 규칙 판정과 검색 근거를 쉬운 말로 설명합니다.
6. 사용자는 공식 안내와 신청 경로에서 최종 조건을 확인합니다.

## AWS 구성

- S3 + CloudFront: React 19·TypeScript·Vite로 빌드한 정적 소개 페이지와 체험 UI
- Cognito: 로그인, 게스트 모드는 로그인 없이 사용
- EC2 + ALB: FastAPI, 규칙 엔진, 크롤러, 벡터 검색
- RDS PostgreSQL + pgvector: 혜택·공식 원문·임베딩·선택적 사용자 프로필
- Lambda + Amazon Bedrock: 근거 기반 AI 설명
- Secrets Manager, IAM, SSM, CloudWatch: 비밀·권한·원격 운영·오류 지표

세부 데이터 흐름과 신뢰 경계는 [아키텍처 문서](docs/ARCHITECTURE.md), 추천 알고리즘 검토는 [계획 준수 검토](docs/PLAN_COMPLIANCE_REVIEW.md), 화면 설계 선행 작업은 [화면 설계 브리프](docs/SCREEN_DESIGN_BRIEF.md), 배포 순서는 [배포 문서](docs/DEPLOYMENT.md)를 확인하세요.

## 로컬 실행

프론트엔드 개발 서버 실행:

```bash
npm ci
npm run dev
```

브라우저에서 `http://localhost:5173`과 `http://localhost:5173/app/`을 엽니다. API가 없으면 공식 데이터 4건으로 된 오프라인 시연 모드가 사용됩니다. 프로덕션 빌드를 확인할 때는 `npm run build && npm run preview`를 사용합니다.

전체 API·RDS 실행:

```bash
docker compose up --build
```

`public/config.js`의 `apiBaseUrl`을 `http://localhost:8000`으로 바꾸면 로컬 RDS API를 사용합니다. 배포 시에는 `scripts/write-runtime-config.mjs`가 빌드 결과의 `dist/config.js`에 Cognito와 API 설정을 주입합니다. 크롤러의 Bedrock 임베딩 호출은 AWS 자격 증명과 모델 접근 권한이 있을 때 실행합니다.

## 검증

```bash
npm run verify
python -m unittest backend.tests.test_rules
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
```

ESLint·TypeScript 타입 검사·데이터 계약·React 컴포넌트·규칙 엔진·Lambda 프롬프트 테스트와 Vite 정적 빌드를 `npm run verify`로 검사합니다. GitHub Actions는 같은 검증 뒤 Terraform `fmt/init/validate`를 수행합니다. 실제 `plan/apply`와 배포에는 AWS 계정 권한이 필요합니다.

## 데이터 원칙

- 자동 크롤링 대상은 `crawler/sources.json`의 공식 기관 URL allowlist로 제한합니다.
- 크롤러 원문과 임베딩은 검색·설명 근거이며, 자격 판정 규칙을 자동 변경하지 않습니다.
- 구조화된 규칙 변경은 사람이 원문을 확인한 뒤 검토·반영합니다.
- 불명확한 조건은 `확인 필요`로 표시합니다.
- 로그인하지 않은 사용자의 입력은 저장하지 않습니다. 로그인 사용자의 프로필 저장은 API 호출 시에만 수행합니다.

## 저장소 구조

```text
app/             `/app/` React 진입 HTML
assets/          공통 디자인 토큰과 반응형 스타일
src/             React 화면·컴포넌트, 타입, 규칙 엔진, Cognito PKCE, API 클라이언트
public/          Vite가 그대로 복사하는 런타임 설정
tests/           Vitest 규칙 엔진 테스트와 React Testing Library 설정
.kiro/           팀 공용 에이전트, 프로젝트 전용 설계·구현·검증 스킬
backend/         EC2 FastAPI 애플리케이션
crawler/         공식 출처 수집·청크·Bedrock 임베딩
database/        PostgreSQL/pgvector 스키마와 데모 데이터
lambda/ai/       Bedrock 기반 설명 Lambda
infra/           AWS Terraform
docs/            범위·작업·아키텍처·배포 문서
```

팀 공용 에이전트는 작업 유형에 따라 `.kiro/skills/`의 돈드림 전용 스킬을 필요한 경우에만 불러옵니다. `npm run check:skills`로 스킬 frontmatter와 에이전트 연결을 검사합니다.

## 주의

Terraform은 EC2, ALB, RDS 등 과금 리소스를 생성합니다. 발표 후에는 `terraform destroy` 또는 필요한 리소스만 유지하는 비용 정리 절차를 반드시 수행하세요.
