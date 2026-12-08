# Scope Review

초기 검토에서는 발표형 MVP의 성공 가능성을 위해 EC2·RDS·벡터 DB·크롤링·로그인을 제외했으나, 이후 팀장이 이 항목들이 과목의 실제 설계·배포 요구이며 메인 기능이라고 명시했다. 현재 범위는 그 승인에 따라 변경됐다.

| 요구 | 현재 판단 | 구현 경계 |
|---|---|---|
| EC2 | 필수 | FastAPI, 규칙 엔진, 크롤러, 벡터 검색 |
| RDS | 필수 | PostgreSQL 16 + pgvector, private subnet |
| Lambda | 필수 | 제한된 자연어 해석·근거 선택. 실행·판정은 EC2가 통제 |
| 자동 크롤링 | 필수 | 공식 URL allowlist, 변경 해시, 12시간 타이머 |
| 벡터 DB | 필수 | 크롤링 원문의 자연어 검색에만 사용 |
| 로그인 | 필수 | Cognito PKCE, 게스트 시연 병행 |
| S3·CloudFront | 필수 | 소개 페이지와 체험 UI |

## 계속 제한하는 범위

- LLM이 자격 규칙을 자동 변경하는 기능
- 비공식·무제한 웹 크롤링
- 별도 에이전트 저장소와 범용 오케스트레이션 플랫폼
- Kubernetes/ECS, 다중 마이크로서비스, CQRS
- 관리자 CMS, 실시간 알림, 결제

## 검증 원칙

코드 존재와 실제 AWS 배포는 별개의 완료 조건이다. Terraform이 작성돼도 `validate/plan/apply`와 외부 URL 검증 전에는 인프라를 완료로 표시하지 않는다. 크롤러·pgvector·Cognito·Bedrock 역시 실제 RDS와 배포 환경을 통과하기 전까지 `REVIEW` 상태를 유지한다.

2026-12-08 대화 전환은 기존 FastAPI·Lambda 안에서 처리한다. MCP 서버·AgentCore Gateway·범용 에이전트 프레임워크·대화 DB는 도입하지 않는다.
