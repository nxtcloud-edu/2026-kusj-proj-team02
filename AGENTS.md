# Team Project Instructions

## 목표와 마감

- 목표: 대학생 맞춤형 지원금·혜택 탐색 서비스 1개를 완성하고 접근 가능한 링크로 배포한다.
- 소개 페이지: 서비스 1개당 1개. 정적 페이지로 제작하여 AWS S3에 배포한다.
- 발표: 2026년 12월 15일, 포스터·노트북 체험 형식이다.
- 최우선 성공 기준: 다른 학생이 설명 없이도 3분 안에 핵심 흐름을 체험하고 추천 결과와 공식 신청 경로를 확인할 수 있어야 한다.

## 세션 시작 절차

1. 사용자의 이름을 `docs/TEAM.md`와 대조한다. 이름은 작업 프로필 선택용이며 인증 수단이 아니다.
2. 현재 디렉터리, Git 저장소, remote, branch, upstream, staged/unstaged/untracked 변경, ahead/behind 상태를 확인한다.
3. 가능하면 안전한 읽기 작업인 `git fetch --prune` 후 원격 상태와 비교한다. 실패하면 최신이라고 주장하지 않는다.
4. `docs/MVP_SCOPE.md`, `docs/TASKS.md`, 본인 진행 기록, 실제 코드와 테스트를 읽는다.
5. 작업 선택은 `docs/TASKS.md`의 「작업 선택 규칙」을 따른다.
6. 작업 유형, 사용자 목표, 확인 가능한 완료 조건, 영향받는 경계와 검증 방법을 짧게 알리고 바로 진행한다.

## 현재 Git 작업 모드

- 2026-12-09 사용자가 팀 협업 재개를 확인했다. 역할과 코드 소유권은 `docs/TEAM.md`를 따르고, 김민세는 팀장 조정·통합 작업을 맡는다. 기존 단독 개발 기록은 과거 이력으로 보존한다.
- 팀 작업은 최신 `origin/main`에서 작업 브랜치를 만들어 로컬 검증 후 PR로 통합한다. 팀원별 실제 작업·브랜치는 본인 진행 기록과 원격 상태로 확인하며 추측하지 않는다.
- 완료 브랜치는 커밋이 main에 보존된 것을 확인한 뒤 삭제한다. force push는 하지 않는다.
- 현재 범위는 구현과 로컬 검증이다. AWS 배포·AWS 호출 테스트는 사용자가 다시 요청할 때까지 수행하지 않는다.

## 구현 원칙

- 기존 코드와 확정된 기술 스택을 우선한다. 프론트엔드는 팀장 승인에 따라 React 19·TypeScript·Vite를 사용하며, 추가 프레임워크 교체는 다시 승인받는다.
- 리포지토리 경계는 `apps/web`, `services/{api,crawler,ai-explainer}`, `database`, `infrastructure`, `tooling`을 따른다. 새 루트 런타임 폴더를 임의로 만들지 않는다.
- API 의존성은 `api → services → domain/repositories` 방향을 유지하고, API와 crawler가 서로의 구현을 import하지 않게 한다.
- 언어가 다른 서비스 사이에는 공용 코드보다 HTTP·DB 계약과 계약 테스트를 사용한다. 실제 소비자 둘 이상이 생기기 전에는 범용 shared 패키지를 만들지 않는다.
- 새 저장소라면 정적 우선 구조를 사용한다. 기본 배포 형태는 `/` 소개 페이지와 `/app` 체험 서비스를 포함한 하나의 정적 빌드다.
- 자격 판정은 LLM의 자유 판단이 아니라 테스트 가능한 결정론적 규칙으로 구현한다.
- 각 혜택 데이터에는 공식 출처 URL, 신청 URL, 확인일, 신청 기간 또는 상시 여부를 둔다.
- 불확실한 조건은 `확인 필요`로 표시하고 임의 추정하지 않는다.
- 게스트 입력은 서버에 저장하지 않는다. 해커톤에서는 로그인·프로필 영구 저장을 구현하지 않는다.
- 클라이언트 코드에 API 키를 넣지 않는다.
- 기존 구현과 무관한 추상화, 범용 플랫폼, 미래 확장용 계층을 만들지 않는다.
- 기능·버그·리팩터링·조사·인프라·재개 중 작업 유형을 먼저 고르고 `.kiro/skills/dondream-execution`의 해당 플레이북을 적용한다.
- 다단계 변경은 한 단위마다 가까운 검증을 통과시킨 뒤 다음 단계로 진행한다.
- 두 번 이상 같은 전제를 둔 시도가 실패하면 전제를 직접 검증하고, 도움이 없던 실험 코드는 제거한다.

## 승인된 AWS 범위와 오버엔지니어링 금지

팀장 요구와 과목 배포 조건으로 다음은 승인된 필수 범위다.

- S3 소개·Amplify HTTPS 수동 배포 정적 프론트엔드
- EC2 FastAPI·규칙 엔진·공식 출처 allowlist 크롤러
- RDS MySQL·API 코사인 검색
- 기존 Lambda에서 Gemini 또는 Bedrock 중 설정된 하나를 통한 의도 해석·근거 설명
- 로그인 없는 게스트 시연 모드

### 해커톤 환경 제한 (2026-12-08 사용자 지시, 이전 승인보다 우선)

- 기존 RDS `nxt-kusj-dl-3tier`: MySQL 8.4.11, db.t4g.micro, admin, MasterUserSecret 없음. 기존 인스턴스/데이터를 삭제·교체하지 않는다.
- MySQL JSON 임베딩 + API 코사인 검색으로 기능을 유지한다. AWS 인증은 역할, DB 인증은 별도 비밀번호다.
- 리전 us-east-1. Bedrock 선택 시 미국 리전·`us` 추론 프로필을 사용한다. 기본 AI 공급자는 Gemini이며 모델 ID는 환경 변수로 바꿀 수 있다. Titan 임베딩의 별도 모델 접근 권한은 실제 확인한다.
- EC2 t3.nano~t3.medium, SafeInstanceProfile-{username}. Lambda는 SafeRole-{username}, 새 역할 생성 금지.
- S3 버킷 이름은 실제 실습 username으로 시작한다. RDS는 실습 지침상 public access이며 3306 접근은 제한하고 TLS 검증한다.
- 허용 서비스: EC2, Lambda, RDS, DynamoDB, S3, API Gateway, Amplify, SQS, SNS. 허용 목록 전체를 도입할 필요는 없다.
- 금지: Cognito, Route 53, ACM, CodeDeploy/CodeBuild/GitHub Actions, Access Key 발급, ElastiCache/CloudFront, ELB/ASG/DB Cluster, private subnet/route table/VPC endpoint 생성, EKS/MSK, Grafana/Prometheus, fine tuning/provisioned throughput.
- 배포는 수동. 기존 AWS 자원과 역할을 사용하며 과거 Terraform 생성 경로를 복구하지 않는다. 상세는 docs/DEPLOYMENT.md.
- AI Lambda는 `AI_PROVIDER=gemini|bedrock` 중 하나만 호출한다. 기본값은 `gemini`, 자동 공급자 전환은 없다. Gemini 키는 Lambda 서버 환경에서만 설정하고 저장소·브라우저에 넣지 않는다.
- Cloud9을 사용한다면 t2.micro, t3.small, m5.large만 사용한다. 현재 구성에는 추가하지 않는다.

다음은 별도 승인 없이 추가하지 않는다.

- 별도 Agent Repository 또는 범용 AI 오케스트레이션 서버
- Kubernetes/ECS, 다중 마이크로서비스, 이벤트 버스, CQRS
- 비공식 웹 전체를 대상으로 한 무제한 크롤링
- 관리자 CMS, 실시간 알림
- 대규모 요구사항 추적 시스템, 중복 문서, 형식적 ADR
- 여러 구현자·검토자·검증자 에이전트를 역할별로 분리한 체계

## 완료 기준

작업은 다음을 모두 만족할 때만 완료로 표시한다.

- Acceptance Criteria가 실제 동작으로 충족된다.
- 관련 테스트 또는 재현 가능한 수동 검증을 수행했다.
- 저장소의 lint/typecheck/test/build 중 존재하는 검증을 통과했다.
- 사용자가 보는 화면 변경은 모바일과 노트북 크기에서 확인했다.
- `docs/TASKS.md` 또는 해당 GitHub Issue와 본인 진행 기록을 갱신했다.
- 각 완료 주장을 실행한 명령·응답·화면·배포 URL 중 하나와 연결했고, 실행하지 못한 검증은 미검증으로 표시했다.

## 안전한 중단과 재개

- 세션이 멈추면 현재 검증 단위를 끝내거나 변경 전 상태로 되돌린다.
- 팀원별 progress 파일에 목표·완료 조건, 완료한 단위, 검증 결과, 현재 Git 상태, 정확한 재개 지점과 다음 명령을 남긴다.
- 다음 세션은 기록과 실제 diff를 대조하고 완료한 작업을 반복하지 않는다.

## Git 안전 규칙

- 기존 사용자 변경을 덮어쓰지 않는다.
- `git reset --hard`, `git clean -fd`, force push를 하지 않는다. 브랜치 보호가 활성화되면 해당 규칙을 우선한다.
- 팀원 담당 영역이나 공통 계약을 바꿔야 하면 먼저 영향과 이유를 기록하고 승인을 요청한다.
- 커밋·push·PR은 사용자의 요청 또는 저장소의 확정된 워크플로가 허용할 때만 수행한다.
- 실제 실행하지 않은 테스트, 존재하지 않는 커밋이나 배포 URL을 만들지 않는다.

## 최종 보고 형식

- 구현한 사용자 가치
- 변경 파일
- 실행한 검증과 결과
- 남은 위험 또는 미검증 항목
- 다음 한 작업

