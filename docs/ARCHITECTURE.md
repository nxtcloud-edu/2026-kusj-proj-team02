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
    EC2 --> L["Lambda 자연어 해석·근거 선택"]
    L --> B["Amazon Bedrock"]
    EC2 --> W["공식 사이트 allowlist 크롤러"]
    W --> RDS
```

## 서비스 책임

| 구성 | 책임 | 저장 데이터 |
|---|---|---|
| S3·CloudFront | React 소개/체험 UI, HTTPS, 동일 출처 API 라우팅 | Vite 정적 빌드만 |
| Cognito | 이메일 로그인, 토큰 발급 | 인증 정보 |
| EC2 | 대화 제어·입력 검증, 결정론적 판정, 벡터 검색, 크롤러 스케줄 | 로컬 영속 데이터 없음 |
| RDS PostgreSQL | 혜택, 규칙, 원문 버전, 1024차원 임베딩, 선택적 사용자 프로필 | 서비스 데이터 |
| Lambda | 제한된 자연어 도구 요청·근거 선택을 Bedrock에 요청 | 영속 저장 없음 |
| Bedrock | 사용자 발화의 의도·명시 조건 추출, 기존 판정 근거 선택 | 모델 호출 |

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

## 대화 오케스트레이션 · CHAT-01 구현 기준

`React → POST /api/chat → services/conversation.py → 기존 추천 서비스`가 하나의 실행 흐름이다. 자유 발화에서만 기존 Lambda가 Bedrock Converse의 `interpret_turn` 도구 요청 1개를 받는다. Lambda는 모델 호출 어댑터이며 도구를 직접 실행하지 않는다. FastAPI가 스키마·필드 범위·발화 인용·카탈로그 ID를 검증하고 허용 동작을 실행한다. 범용 에이전트 프레임워크·별도 서비스·새 DB 테이블은 추가하지 않는다.

- 모델 역할: 추천/필터/정렬/설명/도움말/초기화/범위 밖 요청의 구분과 사용자가 명시한 조건 추출.
- 서버 역할: 확인 전 조건 적용 금지, 다음 질문 선정, 추천·판정·점수·공식 URL, 오류 복구. 사용자가 모르는 조건은 unknown이며 추정하지 않는다.
- 모델의 조건 제안은 원문 인용과 함께 검증하고 확인 카드에서 사용자에게 적용받는다. 인용 일치는 의미 정확성 보장이 아니므로 사용자 확인을 생략하지 않는다.
- 자유로운 모델 문장을 최종 자격 설명에 사용하지 않는다. 결과·안내는 검증한 상태와 규칙 사유로 렌더링한다. 프롬프트만으로 완벽한 이해를 보장한다고 주장하지 않는다.
- `message`는 모델 해석 1회, `confirm`·`continue`는 모델 없이 확인된 조건으로 단계 계산. 무한 도구 루프·자동 재시도 없음.
- 게스트 상태는 탭 메모리에 두고 요청마다 보낸다. 서버는 이를 불신 입력으로 검증한다. state/confirm은 인증 또는 저장 동의가 아니다. 이 API에는 쓰기 기능이 없다.
- 대화 문맥은 확인된 profile/query/sort/filters와 서버가 계산한 현재 질문이다. 전체 발화 이력·대화방·영구 메모리는 서버에 보내거나 보관하지 않는다. 불명확한 혜택 지칭은 이름을 다시 묻는다.
- 한 자연어 요청은 한 카탈로그 스냅샷을 사용한다. 후속 요청은 최신 카탈로그로 재평가한다. 과거 카드와 새 설명의 시점은 다를 수 있다.
- 모델 실패는 HTTP 200 + fallback으로 입력을 보존하고 선택형 입력을 제공한다. DB 실패는 503, 명시적 오프라인 시연은 고정 스냅샷과 제한된 입력을 사용한다.

### 모델 생성 예시 답변 · 최신 승인 설계

사용자는 현재 질문에 대한 예시를 선택하거나 직접 답한다. 모델은 기존 공식 자료·규칙·질문 문맥을 바탕으로 예시를 생성하고, 서버는 허용 값·근거·형식을 검증한다. 웹은 `question.suggestedReplies`를 입력창 위 가로 스크롤 배지로 렌더링한다. 선택은 입력 초안만 채우며 수정/전송 후 기존 조건 확인 흐름을 따른다. 별도 선택형 모드는 없앤다.

기존 Lambda에 `suggest_answers` 작업을 추가할 예정이며, 서버가 다음 질문을 정한 뒤 선택적으로 최대 1회 호출한다. 자연어 해석 1회와 합쳐 최대 2회가 될 수 있으므로 요청 전체 시간 예산을 나눠 쓴다. 생성 실패는 배지 없는 정상 질문으로 처리하고, 해석 실패와 구분한다. 추가 서비스·DB·MCP는 없다. 상세 계약·검증·호출 예산은 [API 명세](API.md#예시-답변-생성--2026-12-08-승인-설계-chat-04-구현-예정)를 따른다. 아직 런타임 미구현이며 CHAT-04에서 기존 선택형 UI를 대체한다.

### MCP 결정

현재 소비자는 자체 웹 서비스 하나다. 모델 도구 요청을 FastAPI 내부 함수로 직접 연결한다. MCP 서버·Gateway·인증 경계를 지금 추가하지 않는다. 외부 ChatGPT/Claude 소비자가 실제 필요해질 때 같은 서비스를 감싸는 얇은 MCP 어댑터를 검토한다. MCP는 연결 표준이며 상태·권한·입력 검증을 대체하지 않는다.

### 참고한 공개 설계

- [Salesforce Agent Script](https://developer.salesforce.com/docs/ai/agentforce/guide/ascript-ref-tools.html): 코드로 도구 사용 조건 제한.
- [Google의 생성형·결정론적 흐름](https://docs.cloud.google.com/dialogflow/cx/docs/generative-deterministic): 자연어 이해와 명시적 실행 흐름 분리.
- [Intercom Data connectors](https://www.intercom.com/help/en/articles/9916507-data-connectors-faqs): 백엔드 실행·서버 권한 검증.
- [Bedrock client-side tool use](https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use-client-side.html): 애플리케이션이 도구 요청을 받아 실행. 여기서 client는 브라우저가 아닌 서버 애플리케이션이다.
- [MCP 구조](https://modelcontextprotocol.io/docs/learn/architecture): 모델 운영 정책과 연결 프로토콜의 분리.

## 추천 파이프라인

1. EC2가 RDS에서 활성 혜택과 사람이 검토한 `eligibility_rules`를 읽는다.
2. 순수 규칙 엔진이 세 상태와 조건별 이유를 만든다.
3. 자연어 질의가 있으면 Titan Embeddings로 쿼리를 변환하고 pgvector cosine distance로 원문 청크를 검색한다.
4. 상태를 우선으로 유지하면서 의미상 가까운 혜택을 같은 상태 안에서 앞에 배치한다.
5. AI 설명 요청 시 규칙 결과와 검색된 공식 원문만 Lambda로 보낸다.
6. 모델은 사유 인덱스만 제안하고 Lambda가 상태·기간·공식 URL을 직접 조합한다. 자유 문장은 결과에 사용하지 않는다.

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
