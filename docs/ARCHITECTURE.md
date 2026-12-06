# Architecture

## 결정

과목·팀 요구사항에 따라 EC2, RDS, Lambda를 실제 서비스 경로에 사용한다. 자동 수집 원문을 자연어로 검색하는 기능이 메인이므로 RDS PostgreSQL에 `pgvector`를 활성화한다. 다만 자격 판정은 벡터 유사도나 LLM에 맡기지 않고 구조화 규칙으로 분리한다.

```mermaid
flowchart TD
    U["학생 · 발표 관람자"] --> CF["CloudFront"]
    CF --> S3["S3 React 정적 UI"]
    CF --> ALB["ALB"]
    ALB --> EC2["EC2 FastAPI"]
    EC2 --> RDS["RDS PostgreSQL + pgvector"]
    EC2 --> L["Lambda AI 설명"]
    L --> B["Amazon Bedrock"]
    EC2 --> W["공식 사이트 allowlist 크롤러"]
    W --> RDS
```

## 서비스 책임

| 구성 | 책임 | 저장 데이터 |
|---|---|---|
| S3·CloudFront | React 소개/체험 UI, HTTPS, 동일 출처 API 라우팅 | Vite 정적 빌드만 |
| Cognito | 이메일 로그인, 토큰 발급 | 인증 정보 |
| EC2 | API, 결정론적 판정, 벡터 검색, 크롤러 스케줄 | 로컬 영속 데이터 없음 |
| RDS PostgreSQL | 혜택, 규칙, 원문 버전, 1024차원 임베딩, 선택적 사용자 프로필 | 서비스 데이터 |
| Lambda | EC2가 보낸 판정·검색 근거를 Bedrock 프롬프트로 제한 | 영속 저장 없음 |
| Bedrock | 원문 근거를 쉬운 한국어로 요약 | 모델 호출 |

## 소스 경계

| 런타임 | 소스 경로 | 내부 경계 |
|---|---|---|
| React Web | `apps/web/` | `pages → domain/shared`; Python 구현을 import하지 않음 |
| FastAPI | `services/api/` | `api → services → domain/repositories` 단방향 |
| Crawler | `services/crawler/` | 독립 DB·AWS 설정, API 구현 import 금지 |
| AI Lambda | `services/ai-explainer/` | 순수 prompt core와 AWS handler 분리 |
| PostgreSQL | `database/` | migration과 seed 분리 |
| 실행·AWS | `infrastructure/` | local, docker, aws/terraform 계층화 |

상세 파일 배치와 의존성 규칙은 `docs/REPOSITORY_ARCHITECTURE.md`를 따른다.

## 대화 오케스트레이션

클라이언트가 기본 정보와 현재 턴의 답변을 보내면 FastAPI가 활성 공고 전체를 읽는다. 규칙 엔진의 중간 판정으로 추가 질문이 결과를 바꿀 수 있는 공고를 고르고, 이 공고들의 미응답 필드를 합친다. 응답은 다음 질문 하나 또는 최종 목록이다. 마감·확정 탈락 공고는 질문 생성에서만 빠진다. 필요한 답이 모두 있으면 아래 순위·근거 처리를 수행한다. 중간 턴은 검색·AI 호출 없이 끝난다. 누적 답변은 탭 메모리, 질문 선정은 API, 공식 규칙은 RDS가 담당한다. [HTTP 계약](API.md)

## 추천 파이프라인

1. EC2가 RDS에서 활성 혜택과 사람이 검토한 `eligibility_rules`를 읽는다.
2. 순수 규칙 엔진이 세 상태와 조건별 이유를 만든다.
3. 자연어 질의가 있으면 Titan Embeddings로 쿼리를 변환하고 pgvector cosine distance로 원문 청크를 검색한다.
4. 상태를 우선으로 유지하면서 의미상 가까운 혜택을 같은 상태 안에서 앞에 배치한다.
5. AI 설명 요청 시 규칙 결과와 검색된 공식 원문만 Lambda로 보낸다.
6. Lambda 시스템 프롬프트는 상태 변경·새 조건 생성·마감 공고의 신청 가능 표현을 금지한다.

현재 코드는 위 흐름의 프로토타입이다. 최종 추천순은 상태 그룹을 절대 우선하고 같은 상태 안에서만 조건 충족도·의미 관련도·마감 긴급도·데이터 최신성·완전성 점수를 사용한다. 상세 가중치, 중복 제거, 동점 규칙, 정렬·필터 계약은 `docs/PLAN_COMPLIANCE_REVIEW.md`를 기준으로 구현한다.

## 크롤링 정책

- `services/crawler/src/dondream_crawler/sources.json`에 등록된 공공기관·공식 사업 사이트만 수집한다.
- EC2 systemd timer가 12시간마다 실행하고 URL+SHA-256 해시로 변경분만 저장한다.
- HTML의 스크립트·탐색·푸터를 제거하고 겹침이 있는 900자 청크로 나눈다.
- 원문 변경은 검색 인덱스만 자동 갱신한다. 자격 규칙은 자동 수정하지 않는다.
- 실패는 `crawl_runs`에 남기고 부분 성공과 전체 실패를 구분한다.

## 인증·개인정보

- Cognito Hosted UI의 Authorization Code + PKCE를 사용하며 클라이언트 시크릿을 브라우저에 두지 않는다.
- 게스트는 추천·AI 설명을 사용할 수 있지만 프로필은 저장하지 않는다.
- Cognito 토큰이 검증된 경우에만 `user_profiles`를 upsert한다.
- RDS는 private subnet에 두고 EC2 보안 그룹에서만 5432 접근을 허용한다.
- EC2 SSH 포트를 열지 않고 SSM으로 운영한다.

## 의도적으로 분리한 것

벡터 DB는 “관련 원문 찾기”에 강하지만 “법적·행정적 자격 판정”의 참/거짓을 보장하지 않는다. 그래서 pgvector/AI는 검색과 설명, JSON 규칙은 판정이라는 경계를 유지한다.
