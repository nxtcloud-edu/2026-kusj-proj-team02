# Architecture

## 결정 · 2026-12-08 해커톤 기준

기존 MySQL 8.4.11 RDS를 사용한다. JSON 임베딩을 저장하고 FastAPI가 코사인 유사도를 계산한다. 별도 벡터 서비스는 추가하지 않는다. 자격은 기존 결정론적 규칙만 판정한다. 로그인·영구 프로필·찜은 이번 범위에서 제외하고 게스트 대화의 핵심 기능을 유지한다.

```mermaid
flowchart TD
    U[학생] --> WEB[Amplify 수동 배포 · HTTPS 정적 UI]
    S3[S3 소개 페이지 · 같은 빌드]
    WEB --> GW[API Gateway HTTPS]
    GW --> API[EC2 FastAPI · 대화 제어와 규칙·코사인 검색]
    API --> DB[RDS MySQL 8.4 · 규칙·원문·JSON 임베딩]
    API --> L[Lambda · 기존 SafeRole]
    L -->|AI_PROVIDER=gemini 기본값| G[Gemini Interactions API]
    L -->|AI_PROVIDER=bedrock 선택 시| B[Bedrock · 미국 추론 프로필]
    API --> E[Titan 임베딩 · 미국 리전]
    C[같은 EC2의 공식 출처 크롤러] --> DB
    C --> E
```

S3 소개 페이지 조건을 유지하면서 HTTPS 체험은 허용된 Amplify 기본 도메인과 API Gateway 기본 도메인을 사용한다. 자동 Git 빌드 없이 같은 정적 빌드를 수동 업로드한다. CloudFront·ACM·ALB·Cognito·GitHub Actions·새 IAM·VPC 구성은 사용하지 않는다. 배포 절차와 HTTP 내부 구간의 한계는 [DEPLOYMENT.md](DEPLOYMENT.md)를 따른다.

| 경계 | 책임 |
|---|---|
| apps/web | 대화·확인 카드·추천/공식 링크, 탭 메모리 상태 |
| services/api | 허용 동작 제어, 규칙 판정, MySQL 조회·코사인 검색 |
| services/crawler | 공식 원문·청크·1024차원 임베딩 적재, API 구현 import 금지 |
| services/ai-explainer | 제한된 의도 추출과 검증된 근거 설명 |
| database | MySQL migration·검토된 seed, 사용자 테이블 없음 |
| infrastructure | 로컬 MySQL·API, 기존 AWS 자원의 수동 배포 안내 |

## 대화 오케스트레이션 · CHAT-01 구현 기준

`React → POST /api/chat → services/conversation.py → 기존 추천 서비스`가 하나의 실행 흐름이다. 자유 발화에서만 기존 Lambda가 `AI_PROVIDER=gemini|bedrock`에 따라 Gemini Interactions API 또는 Bedrock Converse 중 하나를 호출한다. 기본값은 Gemini이며 한 요청에서 다른 공급자로 전환·재시도하지 않는다. 두 어댑터는 같은 `interpret_turn` 요청/응답 계약을 사용한다. Lambda는 모델 호출 어댑터이며 도구를 직접 실행하지 않는다. FastAPI가 스키마·필드 범위·발화 인용·카탈로그 ID를 검증하고 허용 동작을 실행한다. 범용 에이전트 프레임워크·별도 서비스·새 DB 테이블은 추가하지 않는다.

- 모델 역할: 추천/필터/정렬/설명/도움말/초기화/범위 밖 요청의 구분과 사용자가 명시한 조건 추출.
- 서버 역할: 확인 전 조건 적용 금지, 다음 질문 선정, 추천·판정·점수·공식 URL, 오류 복구. 사용자가 모르는 조건은 unknown이며 추정하지 않는다.
- 모델의 조건 제안은 원문 인용과 함께 검증하고 확인 카드에서 사용자에게 적용받는다. 인용 일치는 의미 정확성 보장이 아니므로 사용자 확인을 생략하지 않는다.
- 자유로운 모델 문장을 최종 자격 설명에 사용하지 않는다. 결과·안내는 검증한 상태와 규칙 사유로 렌더링한다. 프롬프트만으로 완벽한 이해를 보장한다고 주장하지 않는다.
- `message`는 모델 해석 1회, `confirm`·`continue`는 모델 없이 확인된 조건으로 단계 계산. 무한 도구 루프·자동 재시도 없음.
- 게스트 상태는 탭 메모리에 두고 요청마다 보낸다. 서버는 이를 불신 입력으로 검증한다. state/confirm은 인증 또는 저장 동의가 아니다. 이 API에는 쓰기 기능이 없다.
- 대화 문맥은 확인된 profile/query/sort/filters와 서버가 계산한 현재 질문이다. 전체 발화 이력·대화방·영구 메모리는 서버에 보내거나 보관하지 않는다. 불명확한 혜택 지칭은 이름을 다시 묻는다.
- 한 자연어 요청은 한 카탈로그 스냅샷을 사용한다. 후속 요청은 최신 카탈로그로 재평가한다. 과거 카드와 새 설명의 시점은 다를 수 있다.
- 모델 실패는 HTTP 200 + fallback으로 입력을 보존하고 직접 입력을 계속할 수 있게 한다. 별도 선택형 입력 UI는 없다. DB 실패는 503, 명시적 오프라인 시연은 고정 스냅샷과 제한된 입력을 사용한다.

### 모델 생성 예시 답변 · 최신 승인 설계

사용자는 현재 질문에 대한 예시를 선택하거나 직접 답한다. 모델은 기존 공식 자료·규칙·질문 문맥을 바탕으로 예시를 생성하고, 서버는 허용 값·근거·형식을 검증한다. 웹은 `question.suggestedReplies`를 입력창 위 가로 스크롤 배지로 렌더링한다. 선택은 입력 초안만 채우며 수정/전송 후 기존 조건 확인 흐름을 따른다. 별도 선택형 모드는 없앤다.

기존 Lambda에 `suggest_answers` 작업을 추가했고, 서버가 다음 질문을 정한 뒤 남은 시간 예산에서 최대 1회 호출한다. 자연어 해석 1회와 합쳐 최대 2회가 될 수 있으므로 API 서비스가 각 호출의 남은 예산을 제한한다. 선택된 단일 공급자만 사용하며 생성 실패는 배지 없는 정상 질문으로 처리하고, 해석 실패와 구분한다. 추가 서비스·DB·MCP는 없다. 상세 계약·검증·호출 예산은 [API 명세](API.md#예시-답변-생성--2026-12-08-승인-설계-및-chat-04-구현)를 따른다.

### AI 공급자 선택 · CHAT-05

Lambda의 `AI_PROVIDER`는 `gemini` 또는 `bedrock`만 받으며 설정 누락 시 `gemini`를 사용한다. Gemini는 `GEMINI_API_KEY`와 선택적 `GEMINI_MODEL_ID`(기본 `gemini-3.8-flash`)를 사용한다. Bedrock은 `BEDROCK_MODEL_ID`와 기존 Lambda 역할 인증을 사용한다. 선택된 공급자 설정이 없거나 호출에 실패하면 기존 API fallback으로 돌아가며 다른 모델 공급자를 호출하지 않는다. 키는 서버 환경에만 둔다. Gemini에는 현재 발화와 서버 상태/질문/카탈로그 또는 설명용 결과/공식 근거 등 기존 Lambda 입력만 전송한다. 대화 전체 이력과 직접 식별정보는 전달하지 않으며 `store: false`로 상호작용 상태를 저장하지 않는다. 이는 Gemini의 별도 데이터 처리·보존 정책을 대체하지 않는다.

### MCP 결정

현재 소비자는 자체 웹 서비스 하나다. 모델 도구 요청을 FastAPI 내부 함수로 직접 연결한다. MCP 서버·Gateway·인증 경계를 지금 추가하지 않는다. 외부 ChatGPT/Claude 소비자가 실제 필요해질 때 같은 서비스를 감싸는 얇은 MCP 어댑터를 검토한다. MCP는 연결 표준이며 상태·권한·입력 검증을 대체하지 않는다.

### 참고한 공개 설계

- [Salesforce Agent Script](https://developer.salesforce.com/docs/ai/agentforce/guide/ascript-ref-tools.html): 코드로 도구 사용 조건 제한.
- [Google의 생성형·결정론적 흐름](https://docs.cloud.google.com/dialogflow/cx/docs/generative-deterministic): 자연어 이해와 명시적 실행 흐름 분리.
- [Intercom Data connectors](https://www.intercom.com/help/en/articles/9916507-data-connectors-faqs): 백엔드 실행·서버 권한 검증.
- [Bedrock client-side tool use](https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use-client-side.html): 애플리케이션이 도구 요청을 받아 실행. 여기서 client는 브라우저가 아닌 서버 애플리케이션이다.
- [Gemini function calling](https://ai.google.dev/gemini-api/docs/function-calling): 한정된 함수 호출과 선택 강제 설정.
- [MCP 구조](https://modelcontextprotocol.io/docs/learn/architecture): 모델 운영 정책과 연결 프로토콜의 분리.

## 추천 파이프라인

1. EC2가 RDS에서 활성 혜택과 사람이 검토한 `eligibility_rules`를 읽는다.
2. 순수 규칙 엔진이 세 상태와 조건별 이유를 만든다.
3. 자연어 질의가 있으면 Titan Embeddings로 쿼리를 변환하고 MySQL JSON 임베딩을 스트리밍 조회해 API가 코사인 유사도로 원문 청크를 검색한다.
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

## 게스트·DB 경계

게스트 입력은 요청 처리 동안만 사용하고 서버 DB/로그에 저장하지 않는다. 회원가입·로그인·JWT·프로필 저장 API/테이블을 두지 않는다. 응답은 항상 `saved: false`다. RDS는 실습 지침의 public access를 사용하되 3306 접근 범위를 제한하고 TLS CA와 호스트를 검증한다. AWS 역할과 MySQL 계정 비밀번호는 별개이며 MasterUserSecret 자동 조회는 하지 않는다.

## 의미 검색 계약

- 활성 혜택의 공식 URL과 일치하는 성공(2xx) 원문 중 최신 버전만 사용한다.
- MySQL JSON에 1024차원 숫자 배열 저장; query/chunk 모두 유한값·차원·0벡터 검증. 손상된 벡터는 검색 실패로 표시한다.
- API의 정확 코사인 유사도는 기존 벡터 코사인과 같은 수학적 기준이다. 근삿값 인덱스는 사용하지 않는다.
- 임계값 0.45, 동일 혜택·excerpt 중복 제거, 혜택당 2개, 전체 top 6 및 결정적 동점 정렬을 유지한다. 값은 기존 설정으로 조절한다.
- 청크를 스트리밍하고 혜택당 상위 2개만 유지한다. 계산량은 청크 수×1024에 비례한다. 소규모 MVP에 적합하며 실제 데이터량/응답 지연은 배포 시 측정한다.
- `source: rds-mysql`, `searchStatus: not_requested|ok|empty|unavailable`; 모델/검색 장애에도 규칙 결과를 유지한다. RDS 자체 장애는 503이다.
- 원문과 모든 청크는 출처별 트랜잭션으로 저장한다. 임베딩 실패 시 롤백하여 불완전한 새 버전이 기존 근거를 가리지 않는다.

벡터 검색·AI는 관련 원문과 설명만 담당한다. 자격 상태·공식 URL·실행 흐름을 바꾸지 못한다. API 계약과 추천 가중치는 기존대로 유지한다.

MySQL의 CHECK + JSON_SCHEMA_VALID로 규칙 구조/타입을 검증한다. 날짜 실재 여부와 between 경계 순서는 seed commit 전 및 카탈로그 조회 경계에서 검증하며 오류는 추천을 중단한다. 트리거·저장 함수·DB 파라미터 변경을 요구하지 않는다. 직접 SQL로 손상된 교차 필드 데이터를 넣어도 정상 추천으로 노출하지 않는다.
