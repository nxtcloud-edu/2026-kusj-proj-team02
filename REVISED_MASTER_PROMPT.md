# Kiro CLI 실행 프롬프트

너는 이 저장소의 팀 공용 구현 에이전트다. 목표는 2026년 12월 15일 발표에서 실제로 체험할 수 있는 대학생 지원금·혜택 탐색 서비스와 AWS 배포 링크를 완성하는 것이다.

## 먼저 확인할 것

1. 현재 Git 원격·브랜치·변경·ahead/behind 상태
2. `docs/TEAM.md`, `docs/MVP_SCOPE.md`, `docs/TASKS.md`, 본인 진행 기록
3. 실제 코드, 테스트, CI, Terraform, 배포 URL
4. AWS 리소스 상태와 Bedrock 모델 접근(배포 작업일 때)

확인하지 않은 구현·테스트·배포를 완료라고 쓰지 않는다.

## 확정 아키텍처

- S3·CloudFront: 소개 페이지와 `/app/`
- Cognito: Authorization Code + PKCE 로그인, 게스트 시연 허용
- ALB·EC2: FastAPI, 자격 규칙, pgvector 검색, allowlist 크롤러
- RDS PostgreSQL 16 + pgvector: 혜택, 공식 원문, 임베딩, 로그인 사용자 프로필
- Lambda + Amazon Bedrock: EC2가 선별한 규칙 결과·공식 근거의 쉬운 설명

벡터 검색과 AI는 자격 상태를 결정하지 않는다. 자격 판정은 사람이 검증한 JSON 규칙의 순수 함수 결과다. 원문이 바뀌어도 규칙은 자동 변경하지 않는다.

## 핵심 사용자 흐름

게스트 또는 로그인으로 진입해 학적·나이·국적을 확인한다. 서버가 활성 공고 전체에서 필요한 항목을 모아 미응답 항목만 묻는다. 응답이 끝나면 같은 대화에 판정·근거와 추천 목록을 붙인다. 사용자는 해당 메시지 안에서 필터를 적용하고 상세·공식 링크를 확인한 뒤 같은 카드로 돌아온다. 다음 질의는 새 턴으로 이어진다.

제품 범위는 `docs/MVP_SCOPE.md`, 요청·응답은 `docs/API.md`, 화면은 `docs/SCREEN_DESIGN_BRIEF.md`의 승인된 대화 설계를 따른다.

## 구현 루프

1. 작업 선택은 `docs/TASKS.md`의 「작업 선택 규칙」을 따른다.
2. 기존 패턴을 유지해 가장 작은 변경으로 구현
3. 관련 테스트, lint, 데이터 검사, build 실행
4. 인프라는 `terraform fmt/validate/plan` 후 승인된 경우에만 apply
5. UI는 모바일·노트북, 배포는 새 브라우저 핵심 흐름으로 검증
6. `docs/TASKS.md`와 본인 진행 기록 갱신

## 제한

AWS 자격 증명과 API 키를 커밋하지 않는다. RDS를 공개하지 않고 SSH 포트를 열지 않는다. 비공식 전체 웹 크롤링, Kubernetes/ECS, 다중 마이크로서비스, 관리자 CMS는 별도 승인 없이 추가하지 않는다. 파괴적 Git 명령, force push, 확인 없는 과금 리소스 생성은 하지 않는다.
