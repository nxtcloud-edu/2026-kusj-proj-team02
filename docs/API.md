# API 명세

## V14 · 2026-12-15 공식 문서와 상세 상담

POST /api/chat은 action=research_more와 상태의 미해결 항목 및 기존 자료 식별자만 받는다. 기존 components의 type, label, lines를 유지하며 items에 label, value, status, sourceIds를 추가한다. research에는 coverage, canResearchMore와 자료별 처리 상태를 제공한다. 클라이언트 URL은 조회하지 않는다.

## V13 · 후속 질문과 검색 범위 (2026-12-14)

기존 POST /api/chat과 NDJSON의 최종 turn에 선택 필드 `research`를 추가했다. `requested`, `missing`은 한국어 항목명 배열이다. `blockedTerm`은 재학 조건과 입력 일정이 충돌하는 국가근로 학기다. `sources`는 모델에 제공한 중복 제거 후 자료 수다. 실제 문단별 인용은 기존 `paragraphs[].sourceIds`를 따른다. `outsideRegion`은 지역별 지원 범위 밖임을 알린다. `closedNotice`가 있을 때 마감된 공지명과 신청 대상 발췌를 함께 표시한다.

`web`은 이번 요청의 웹 검색 상태다. not_requested는 미실행, disabled는 비활성, unavailable은 실패 또는 시간 부족, empty는 필터를 통과한 자료 없음, ok는 웹 자료 확인이다. 수집 자료의 유무와 구분한다. missing은 검색한 자료에서 해당 항목의 근거를 자동 식별하지 못했다는 뜻이다.

ChatState는 `graduationYearMonth`(YYYY-MM)와 `nextTermEnrollment`(yes/no)를 현재 학적과 구분한다. 검색별 `requestedPeriod`, `outsideRegion`, `detailNeeds`, `unresolved`를 포함한다. 세부 항목은 selection, quota, documents, period, method, amount, contact, examples, coverage, factcheck, eligibility, search 중 최대 네 개다. 게스트가 보낸 상태만으로 자격이나 출처를 확정하지 않는다.

## V12 · 장학금 후속 상담 (2026-12-14)

기존 POST /api/chat JSON 및 NDJSON 형식을 유지한다. ChatState와 topics 항목의 선택 필드 `programName`은 이름으로 찾은 장학사업을 나타낸다. 이전 클라이언트는 필드를 생략해도 된다. 브라우저가 보낸 이름은 조회 단서이며 공식 근거와 자격은 서버가 다시 확인한다. `activeTopicId`는 대분류, `lastIntent`는 이번 질문의 목적이다. 예를 들어 푸른등대 → 신청 조건에서는 장학금·푸른등대를 유지하고 overview에서 eligibility로 바뀐다.

`components[].type=compare`는 두 혜택 또는 지난 회차 기부처별 조건·금액을 표시한다. 과거 예시는 현재 모집이나 개인 수혜 판정에 쓰지 않는다. 조건 정정이 성공하면 응답 state와 결과를 함께 교체한다. `topicRelation=clarify`인 경우 기존 조건을 유지한다. 스트리밍은 마지막 turn의 generated와 failure까지 확인한다. unavailable, rate_limit, invalid_response이면 마지막 성공 상태에서 재시도하고 요청을 중복 반영하지 않는다.

기준 구현: `services/api/src/dondream_api/api/`

## 공통

- Base path: API Gateway HTTPS 기본 주소 또는 로컬 `http://localhost:8000`
- Content-Type: `application/json`
- 인증: 게스트 공개 조회 API. 로그인 토큰·회원 저장 기능 없음. CORS는 허용된 프론트 origin만 사용한다.
- 게스트 요청은 추천·AI 설명을 사용할 수 있지만 프로필을 저장하지 않는다.
- 생년월일은 API 계약에 포함되지 않는다. Web은 브라우저에서 만 나이를 계산해 `age`만 전달한다.

## 고려대 세종 학과 조회와 질문 기반 지역 범위 · ONB-04

온보딩 학교는 고려대학교 세종캠퍼스로 고정한다. 대학알리미의 공식 학교코드는 `0000070`이며, API 요청용 학교명은 `고려대학교(세종)`이다. 공식 확인: [대학알리미 캠퍼스 정보](https://m.academyinfo.go.kr/pubinfo/pubinfo0020/list.do?schlId=0000070). 이 값은 서울캠퍼스와 분리된 세종캠퍼스 기록이다.

### `GET /api/education/majors?q={query}`

- `q`: 2~80자 학과 검색어.
- FastAPI는 한국대학교육협의회 [대학별 학과정보 API](https://www.data.go.kr/data/15158666/openapi.do)의 `SchoolMajorInfoService/getSchoolMajorInfo`를 호출한다. 서버가 `schlId=0000070`, `schlKrnNm=고려대학교(세종)`, 설정 조사연도를 고정 전달한다. 클라이언트는 학교코드를 보낼 수 없다.
- API 응답의 `kediMjrId`, `korMjrNm`을 각각 학과 ID와 표시 이름으로 변환한다. 상태가 `기존` 또는 `신설`인 학사 학과만 검색하며 `폐과`·`통합` 항목은 제외한다. 결과는 `{ "results": [{"id":"U04080100292", "name":"컴퓨터융합소프트웨어학과"}] }` 형태로 최대 20건을 반환한다.
- 기관 오류나 키 누락 시 검토된 학교 학과 목록으로 자동완성을 제공한다. 조회 자체에 실패하면 `503`을 반환한다. 학과는 직접 입력하거나 건너뛸 수 있다.

### 질문으로 결정하는 혜택 지역 메타데이터

프로필에는 거주 지역 필드가 없다. API가 `query`와 현재 사용자 발화에서 서울·세종을 명시한 표현을 결정론적으로 읽는다. 두 도시가 없으면 전국, 한 도시만 있으면 해당 도시, 둘 다 있으면 두 도시를 포함한다. “전국”, “지역 상관없이” 같은 표현은 전국으로 처리하고, 후속 발화의 새 도시 표현은 이전 범위를 갱신한다. 새 지역이 언급되지 않은 후속 턴은 응답의 `state.regionScope`를 대화 문맥으로 유지한다. 프론트엔드는 지역을 추론하지 않는다.

각 혜택의 `regions`는 `national`, `seoul`, `sejong` 중 하나 이상이며, 서버는 전국 혜택과 계산한 범위의 지역 혜택만 결과·추가 조건에 포함한다. 서울·세종 외 지역 한정 사업은 서비스 데이터 범위에 들어오지 않는다. `participatingRegion`은 K-패스 자격 조건이며 서비스 지역 범위와 별개의 규칙 질문이다.

```json
{
  "profile": {"studentStatus":"enrolled", "age":22, "citizenship":"KR"},
  "query":"세종 교통비 지원"
}
```

### 대화형 온보딩 시작

조건 일괄 반환용 `POST /api/onboarding/requirements` 경로는 제거했다. Web은 기본정보를 `POST /api/chat`의 `action: onboard`로 한 번 보낸다. API는 인사와 함께 다음 상태를 반환한다. 관심 query가 비어 있으면 `question.field="query"`로 희망 분야를 묻고, query가 있으면 규칙 기반 조건 질문 또는 결과로 이어간다. 관심 질문 예시는 현재 혜택 카탈로그를 근거로 모델이 생성하고 API가 카탈로그 ID·표현·길이를 검증한다. 대화의 지역 범위는 query에서 서버가 결정한다.

query 질문에는 `전체 혜택 둘러보기` 건너뛰기를 제공한다. 사용자가 query를 생략하면 `state.queryConfirmed=true`로 처리하고 다음 질문으로 진행한다. 조건 질문은 후보를 바꿀 수 있는 미응답 필드 하나만 반환한다. 답변이나 건너뛰기마다 후보 전체를 결정론적으로 다시 계산한다. 각 질문은 `field`, `prompt`, `benefitCount`, `canSkip`, `suggestedReplies`를 포함한다. 규칙 조건의 모름은 profile에 `unknown`으로 명시한다. 지역은 기본정보나 profile로 전송하지 않는다.

```json
{
  "action":"onboard",
  "state":{
    "profile":{"studentStatus":"enrolled","age":22,"citizenship":"KR"},
    "query":"",
    "queryConfirmed":false,
    "regionScope":"national",
    "sort":"recommended",
    "filters":{},
    "education":{"universityId":"0000070","universityName":"고려대학교 세종캠퍼스","majorId":"U04080100292","majorName":"컴퓨터융합소프트웨어학과","yearLevel":3,"admissionYear":2022}
  }
}
```

Data.go.kr 설정은 API 환경의 `DATA_GO_KR_SERVICE_KEY`(학과 검색에 필요)와 `DATA_GO_KR_SURVEY_YEAR`(기본 `2025`)다. 키는 서버에서만 사용한다. 검색을 쓸 수 없으면 학과 선택을 건너뛸 수 있고, 나머지 온보딩은 계속된다.

## `POST /api/chat` · 현재 웹의 대화 계약

상태 없는 조회 API다. 요청 body에 사용자 ID·판정·URL·권한을 받지 않는다. 전체 대화 원문 대신 현재 발화와 확인된 조건만 전달한다.

```json
{"action":"message","message":"재학생이고 만 23세, 대한민국 국적이에요","state":{"profile":{},"query":"","queryConfirmed":false,"sort":"recommended","filters":{}}}
```

- action: `onboard`(기본 정보로 대화 시작), `message`(관심 query 입력 또는 자연어 해석과 짧은 응답), `confirm`(검토한 proposal 적용), `continue`(관심 질문은 전체 탐색으로 확정하거나 현재 조건 하나를 모름으로 건너뛰기).
- message: 자연어 요청에서 필수, 공백 불가, 최대 1,000자. query는 300자 이하.
- state: profile(부분 입력), query, `queryConfirmed`, sort, filters, education. query를 비우면 관심 질문을 보여주고, 관심 query를 직접 입력하거나 예시를 전송하면 해당 문장을 검색 문맥으로 사용한다. query가 비어 있어도 전체 탐색을 선택하면 `queryConfirmed=true`가 된다. 기본/추가 profile 필드의 enum·범위는 추천 API와 동일하며 null은 미응답이다. age는 정수 14~100이고 모름을 지원하지 않는다. 기본 학적·국적은 unknown 가능.
- 성공 응답은 `kind`, `state`, `message`, `generated`, `paragraphs`, `sources`와 선택 필드 `question`, `proposal`, `recommendation`을 반환한다. 실패 계약은 V7 절을 따른다.

| kind | 처리 |
|---|---|
| question | 관심 query 또는 현재 후보에 필요한 조건 하나. question.field/prompt/canSkip/benefitCount/suggestedReplies |
| confirm | 기존 state 보존. proposal의 조건을 확인 카드에 표시하고 사용자가 확인하면 action=confirm으로 보냄 |
| results | recommendation에 기존 결과·근거·정렬·필터 계약을 담음 |
| message | 사용법·범위 밖 요청·대상 불명확 안내. 기존 조건 보존 |
| fallback | 모델 장애·잘못된 도구/스키마/발화 인용. 기존 state와 현재 question 보존, 같은 발화 재시도 |

`continue`는 query를 확정하거나 현재 조건 질문 하나를 `unknown` 처리한다. 인증·동의 증명이 아니며 공개 혜택 조회만 수행하고 저장·삭제 API를 호출하지 않는다. 최종 추천이 준비되면 Web은 대화 옆 결과 패널에 보존한다. 추가 질문 중에는 최근 결과를 이전 추천으로 표시하고 재계산 결과가 오면 패널을 교체한다. 설명 후속 응답은 전체 추천 목록을 유지한다.

현재 서버 질문의 단일 field에 대한 명확한 답은 허용값, 원문 인용, 질문 문맥까지 검증한 뒤 바로 적용한다. 모델이 다른 프로필 field도 함께 바꾸거나 답이 현재 질문과 맞지 않으면 기존 상태를 유지하고 변경을 한 묶음으로 확인한다. 온보딩의 구조화된 명시 입력은 strict schema 검증 후 적용한다.

온보딩도 첫 질문을 모델이 작성한다. 자격 상태·판정 사유·공식 링크의 원본은 서버가 계산한 추천 카드다.

[재생 가능한 자연어 대화 fixture](../services/api/tests/fixtures/chat-contract.json)는 고정 모델 의도를 사용한 실제 HTTP 응답이며 API 테스트에서 게스트로 재생한다. 실제 모델 이해 품질의 증거는 아니다.

### 서버 내부 모델 계약

의도 해석이 필요할 때만 기존 Lambda의 `interpret`를 한 번 호출한다. 구조화 의도와 인용을 검증하고 규칙을 적용한 뒤 `compose_answer`가 문단과 선택 예시를 한 번에 만든다. 해석용 reply는 화면에 노출하지 않는다. 모든 호출은 설정된 단일 공급자를 사용한다.

오류: 422 body 검증 오류, 503 카탈로그 장애. 모델 실패는 200 fallback이며 선택하지 않은 공급자로 재호출하지 않는다. 두 공급자 모두 15초 제한을 쓰고 Lambda 호출은 연결 2초/읽기 18초 제한 및 자동 재시도 0회다. 웹은 20초 제한을 유지한다. 전체 지연·동시성은 실제 공급자 환경에서 별도 실측한다.

공급자 환경 변수는 `AI_PROVIDER`(기본 `gemini`), `GEMINI_API_KEY`, `GEMINI_MODEL_ID`(기본 `gemini-3.5-flash-lite`), `BEDROCK_MODEL_ID`, `AWS_REGION`이다. 선택된 공급자의 필수 설정이 없으면 해당 호출은 실패 처리된다. Gemini 키는 서버에서만 읽으며 웹 설정에 포함하지 않는다.

## 예시 답변 생성 · 2026-12-08 승인 설계 및 CHAT-04 구현

현재 `/api/chat` question 응답은 서버가 검증한 `suggestedReplies`를 포함할 수 있다. 생성 실패·시간 초과·유효 후보 0개는 `suggestedReplies: []`로 처리하며 직접 입력을 유지한다. 별도 선택형 모드·선택형 전용 화면은 만들지 않는다.

### 질문 응답과 사용자 선택

서버가 결정한 현재 `question`에 `suggestedReplies`를 추가한다. 조건 질문은 공식 자료·검토된 규칙을, 첫 query 질문은 현재 카탈로그의 사업명·분야·요약을 바탕으로 모델이 예시를 생성한다. API는 조건 예시의 허용 값·규칙/청크 ID를, query 예시의 카탈로그 ID·표현 근거를 검증한 뒤 프론트에 전달한다. 프론트가 질문별 선택지를 하드코딩하지 않는다.

```json
{
  "kind": "question",
  "question": {
    "field": "participatingRegion",
    "prompt": "주소지가 K-패스 참여 지역인가요?",
    "canSkip": true,
    "benefitCount": 1,
    "suggestedReplies": [
      {"label": "참여 지역에 살아요", "text": "K-패스 참여 지역에 살아요."},
      {"label": "참여 지역이 아니에요", "text": "K-패스 참여 지역에 살지 않아요."},
      {"label": "잘 모르겠어요", "text": "참여 지역인지 잘 모르겠어요."}
    ]
  }
}
```

- `suggestedReplies`: 0~5개. `label`은 공백 제거 후 1~32자, `text`는 1~120자. 중복·빈 값·허용되지 않은 필드는 제거한다. 이 배열은 선택 가능한 답변 예시이며 사용자의 사실이 아니다.
- 배지 선택은 입력 초안에 `text`를 채운다. 사용자가 그대로 전송하거나 수정할 수 있다. 전송 전 API 호출·profile 변경·자동 저장은 없다.
- 전송 시 기존 `action: message`로 선택/수정한 문장을 보낸다. 조건 변경은 기존 `proposal → confirm`을 거친다. 예시 선택을 동의·조건 확인 또는 `continue` 호출로 취급하지 않는다.
- 프론트는 현재 질문 턴의 배지만 활성화한다. 새 질문·답변 수정·새 대화 뒤에는 이전 예시를 비활성화하거나 제거하고, 늦게 도착한 응답도 무시한다.
- 숫자 예시는 공식 조건의 허용 범위·답변 형식을 보여줄 수 있지만 사용자 값을 추정하지 않는다. 통계 출처가 없으면 평균·대표값이라고 부르지 않는다. `unknown` 예시는 `canSkip=true`에만 허용한다.

### 생성 위치·근거·검증

`대화 해석 → 서버의 다음 질문 선정 → 예시 생성 → 검증된 질문 응답` 순서다. 모델이 다음 질문이나 판정 기준을 바꾸지는 않는다.

- 온라인에서는 기존 Lambda의 `task=compose_answer`가 예시도 함께 생성한다. query 질문에는 활성 카탈로그의 ID·이름·분야·요약을, 조건 질문에는 서버가 정한 field/prompt/canSkip·허용 enum/범위·검토된 규칙·공식 URL이 일치하는 원문 청크(혜택당 최대 2개, 발췌 650자)를 전달한다. 매 질문마다 공개 웹을 새로 크롤링하지 않는다.
- 모델은 구조화된 후보 `{label, text, answerValue, basisIds}`를 제안한다. `answerValue`는 서버가 허용 값·자료와의 대응을 검사하기 위한 내부 필드이며, 사용자 프로필에 적용하거나 프론트 실행 명령으로 전달하지 않는다. `basisIds`는 전달된 규칙 ID 또는 원문 청크 ID의 부분집합이어야 한다. 근거가 부족하면 빈 목록을 허용한다.
- 서버는 형식·길이·중복·enum/범위·canSkip·근거 ID를 검증하고, 표현과 answerValue가 불일치하는 후보를 배제한다. 자연어 의미 정합성은 별도 한국어 평가가 필요하며 스키마 검사만으로 보장하지 않는다. 새로운 URL·도구 실행·수집 항목·자격 주장을 예시에 담지 않는다.
- 질문이 확정된 뒤 생성하므로 해석과 합쳐 1회 호출한다고 약속하지 않는다. 자연어 턴은 해석 최대 1회 + 예시 생성 최대 1회, confirm으로 다음 질문이 생긴 턴은 생성 최대 1회다. 질문이 없으면 생성하지 않는다. 별도 에이전트·서버·생성 재시도 루프는 추가하지 않는다.
- 생성은 남은 요청 시간 예산 내에서만 실행한다. 실패·시간 초과·유효 후보 0개면 `suggestedReplies: []`로 정상 질문을 반환한다. 웹의 기존 20초 제한을 무시하고 기존 15초 모델 호출을 단순히 두 번 직렬 실행하지 않는다. 하위 타임아웃·취소 전달은 로컬 테스트하며 실제 p95/비용은 CHAT-02에서 검증한다.
- **예시 생성 실패**는 질문·직접 입력을 막지 않는다. **자연어 해석 실패**는 입력을 보존하고 재시도를 안내한다. 직접 입력 UI가 남아 있다는 것만으로 모델 장애 중 자연어 답변 처리가 가능하다고 주장하지 않는다. 오프라인 시연의 고정 예시는 실시간 모델 생성과 구분한다.

검증: 공식 근거로 생성한 정상/숫자/unknown 예시, 범위 밖·무근거·중복 후보 제거, 생성 실패 시 정상 질문, 예시 선택 시 무요청, 수정 후 전송, 확인 전 상태 불변, 과거 배지/늦은 응답 무효화, 390/768/1440px 가로 스크롤·키보드 동작.

## `GET /health`

응답 `200`:

```json
{"status":"ok","service":"dondream-api"}
```

## `POST /api/recommend/step`

결정론적 단계 조회 계약이다. 현재 웹은 `/api/chat`을 사용하고, 이 경로는 단계 계약 fixture·직접 조회에 유지한다. 클라이언트는 현재 턴의 확인된 기본 정보와 누적 답변만 전달한다. 서버는 매 호출에서 현재 활성 공고 전체와 검토된 규칙을 읽는다. 서버 세션, 게스트 발화 저장, 로그인 프로필 자동 저장은 사용하지 않는다.

최초 요청 예시:

```json
{"profile":{"studentStatus":"enrolled","age":23,"citizenship":"KR"},"query":"교통비와 생활비"}
```

질문 응답 예시:

```json
{"stage":"question","question":{"field":"incomeBracket","prompt":"학자금 지원구간은 몇 구간인가요?","benefitCount":2,"canSkip":true}}
```

다음 요청의 같은 profile에 `"incomeBracket":4`를 추가한다. 생략한 필드는 미응답, 명시적 `"unknown"`은 모름/건너뛰기, `false`와 0은 실제 답이다. 질문별 입력은 지원구간 1~10, 백분위 0~100, 거주 형태 withParents/separateRent/other, 주택 소유·참여 지역 true/false 중 해당 형식을 사용한다. 모든 추가 항목은 unknown을 허용한다.

- 질문은 공고별 field를 한 번만 세고, 확정 탈락·마감 공고를 제외한 영향 공고 수가 큰 순으로 한 개를 반환한다. 동률은 지원구간 → 성적 → 참여 지역 → 거주 형태 → 주택 소유 순이다.
- 답을 바꾸면 전체 후보부터 다시 계산한다. 같은 카탈로그와 기준일·답변이면 같은 다음 질문을 받는다. 공고 변경은 다음 호출에 반영한다.
- 종료 응답은 `stage: results`와 기존 results/evidence/source, `saved: false`를 담는다. 정상 0건은 빈 배열이다. 전체 공고의 세 상태를 유지하므로 마감·탈락도 이유를 확인할 수 있다. query는 최종 순위·근거에만 사용한다.
- 기본 정보 누락·잘못된 값은 422, DB 조회 실패는 503이다. 재시도는 같은 누적 답으로 요청한다. 웹 대화는 `/api/chat`을 사용한다.

## `POST /api/recommend`

직접 추천·AI 설명 요청의 `profile`은 JSON 타입과 허용 enum을 엄격히 검증한다. `age`는 정수 14~100, `incomeBracket`은 정수 1~10 또는 `unknown`, `gradeScore`는 정수 0~100 또는 `unknown`이다. 학적·국적·거주 형태는 지정된 enum만 허용하고, `ownsHome`·`participatingRegion`은 boolean 또는 `unknown`이다. 알 수 없는 필드는 422로 거부한다.

요청:

```json
{
  "profile": {
    "studentStatus": "enrolled",
    "age": 23,
    "citizenship": "KR",
    "incomeBracket": 4,
    "gradeScore": 88,
    "housing": "separateRent",
    "ownsHome": false,
    "participatingRegion": true
  },
  "query": "통학 교통비와 생활비 부담을 줄이고 싶어요"
}
```

응답 핵심 필드:

- `results[]`: 혜택 원본, `status`, `periodState`, `reasons`
- `evidence[]`: API 코사인 검색으로 찾은 공식 원문 청크
- `source`: 현재 `rds-mysql`
- `saved`: 조회 응답은 항상 false

상태 우선순위는 `eligible → needs_review → ineligible`이며 벡터 유사도는 같은 상태 안의 순서에만 영향을 준다.

오류:

- `422`: 요청 schema 오류
- `503`: 혜택 DB를 사용할 수 없음

## `POST /api/ai/explain`

요청은 `profile`, 최대 10개의 `results`, 선택적 `evidence`를 포함한다. payload는 20,000자 이하로 제한한다.

응답:

```json
{"explanation":"...","model":"..."}
```

오류:

- `413`: payload 제한 초과
- `422`: 요청 schema 오류
- `502`: Lambda·선택 AI 공급자 설명 실패

AI 설명은 규칙 엔진의 상태, 마감, 공식 URL을 변경할 수 없다. 최종 OpenAPI 문서는 demo mode의 `/docs`에서 확인한다.

### 추천 결과 조회 계약 (ALG-02~07)

`/api/recommend`와 `/api/recommend/step`의 최종 응답은 같은 조회 옵션을 사용한다. 질문 단계에서는 옵션을 적용하지 않는다. 각 대화 결과 메시지에 그때 사용한 profile, query, sort, filters를 보관하면 상세에서 돌아온 뒤 같은 결과를 표시할 수 있다.

```json
{"profile":{"age":23,"studentStatus":"enrolled","citizenship":"KR","incomeBracket":4,"gradeScore":88,"participatingRegion":true},"query":"교통비","sort":"deadline","filters":{"category":"교통","periodState":"open"}}
```

| 요청·응답 | 계약 |
|---|---|
| sort | 기본 recommended. deadline은 같은 상태에서 유효 마감일 오름차순, verified는 최근 확인일 내림차순 |
| filters | status(eligible, needs_review, ineligible), category, periodState(open, upcoming, closed), provider. 각 키에 단일 값, 키 사이는 AND. 생략·null은 해당 조건 해제 |
| 초기화 | sort를 recommended, filters를 빈 객체로 요청 |
| count / totalCount | 필터 적용 후 / 적용 전 개수. 결과가 없으면 results와 evidence는 빈 배열 |
| filters / sort | 응답에 실제 적용한 조건을 반환 |
| recommendationScore / scoreBreakdown | 각 results 항목의 총점과 가중치 적용 후 항목별 기여 점수 |
| searchStatus | not_requested는 공백 포함 미입력, empty는 임계값 이상 없음, unavailable은 검색 실패, ok는 검색 성공 |
| evidence | 표시되는 혜택의 benefitSlug, chunkId, excerpt, title, sourceUrl, fetchedAt, score |

상태 순서는 모든 정렬에서 고정된다. 추천순 동점은 유효 마감일, 최근 확인일, NFC 정규화된 이름, slug 순으로 비교한다. 상시·종료는 마감일 정렬에서 뒤에 둔다. 조건 점수는 충족 비율과 알려진 규칙 비율의 평균이다. 신청 중인 기간제 공고의 마감 점수는 60일 전부터, 최신성은 확인 후 365일까지 선형으로 계산한다. 완전성은 규칙·공식 URL·신청 URL·서류·확인일·요약의 존재 비율이다. 의미 점수는 해당 혜택 최고 유사도다. 검색 미요청·장애는 나머지 항목으로 100점 환산하고 정상 검색에서 근거가 없으면 의미 점수는 0이다. 기준 가중치(rules, semantic, deadline, freshness, completeness)는 25/40/15/10/10이고 각각 WEIGHT_RULES 등 같은 이름의 환경 변수로 설정한다. 기간은 URGENCY_DAYS, FRESHNESS_DAYS로 설정한다.

**전민서 · 검색 인계** — SIMILARITY_THRESHOLD 기본 0.45(경계 포함), SEARCH_TOP_K 기본 6(전체). 활성 혜택의 공식 URL에서 성공적으로 수집한 최신 문서만 대상으로, 동일 혜택·발췌문은 최고 유사도 1건을 유지한다. 혜택별 상위 2건을 고른 후 전체 top-k를 적용한다. 예를 들어 K-패스 청크 A 0.91, A 0.86, B 0.78, C 0.60이면 A·B를 반환하고 추천에 0.91을 쓴다. 임계값은 초기 설정이며 운영 질의에 대한 정밀도와 지연시간은 DB-04에서 실측한다.

**규칙 배포** — 검수한 정책은 database/seeds/001_benefits.sql의 RDS 시드로 관리한다. 마이그레이션 후 저장소 루트에서 `PYTHONPATH=services/api/src DATABASE_URL=… python tooling/scripts/export-catalog.py`로 웹 스냅샷을 생성한다. 로컬 MySQL 통합 테스트는 활성 행 전체를 스냅샷과 비교한다. 로컬에서는 같은 명령에 `--check`를 붙여 검사한다. 운영 DB에 직접 변경한 정책은 배포용 시드에도 반영한다.

**설명 요청** — profile, query와 표시할 최대 10개의 results(각 항목은 id만 필요)를 전송한다. API는 해당 프로필과 현재 활성 카탈로그로 재판정한다. 기존 요청의 상태·근거는 무시하고 서버가 계산한 상태·기간·점수·사유와 선택된 공식 검색 근거만 Lambda로 보낸다. 미등록 ID는 422, 카탈로그 장애는 503이다. 모델은 사유 인덱스를 선택하고 Lambda가 판정·기간·공식 URL을 출력한다. 모델 응답 형식이 틀리면 규칙 사유로 대체한다.

## 프론트 인계용 대화 예시

[재생 가능한 요청·응답 JSON](../services/api/tests/fixtures/conversation-contract.json)은 12월 7일 시드 기준이다. 원문 발췌와 유사도는 테스트 입력이다. 개발 서버의 `/openapi.json`에서 전체 타입을 확인할 수 있다.

| 순서 | 사용자가 한 일 | 응답과 화면 |
|---|---|---|
| 1 | 재학·23세·대한민국, “통학 교통비” 전송 | 지원구간 질문 |
| 2 | 4구간이라고 응답 | 앞선 답을 남기고 백분위 질문 추가 |
| 3 | 88점이라고 응답 | 참여 지역 질문 추가 |
| 4 | 참여 지역이라고 응답 | 같은 대화에 4건과 판정 사유 표시 |
| 5 | 그 결과에서 교통 분야·마감순 선택 | 전체 4건 중 K-패스 1건과 해당 근거 표시 |
| 6 | 일치하는 공고가 없는 분야 선택 | HTTP 200, count 0, results와 evidence 빈 배열 |

**상세와 근거.** 화면 이동 시 결과 메시지 ID와 선택한 혜택의 `results[].id`를 함께 보관한다. 상세는 그 메시지에 담긴 같은 ID의 항목을 사용한다. 판정·기간·제출 서류·기관 원문·신청 링크를 읽고, 근거는 같은 메시지의 `evidence[].benefitSlug === selected.id`인 청크만 `chunkId`로 식별한다. 공식 확인일은 `verifiedAt`, 원문 수집일은 `fetchedAt`이다. 근거가 없으면 기관 원문 링크를 제공한다. 뒤로가기에서는 필터·정렬·카드 포커스와 스크롤을 복원한다. 이 경로는 추가 HTTP 요청이 없어 새 공고가 들어와도 기존 대화의 판정이 바뀌지 않는다.

**AI 설명.** 4번째 요청의 profile·query에 `"results":[{"id":"k-pass"}]`를 더해 `POST /api/ai/explain`으로 보낸다. 응답 형태는 `{"explanation":"K-패스 · 지원 가능 · 접수 중…","model":"<모델 ID>"}`이다. 설명은 요청 시점의 카탈로그로 재평가하므로 원래 카드의 판정과 기간은 보존한다.

| 상황 | 응답 예시 | 화면 처리 |
|---|---|---|
| 잘못된 입력 | 422, detail 배열의 loc·msg·type | 해당 입력에 오류 표시 |
| 설명 대상 공고가 사라짐 | 422, `{"detail":"unknown benefit id"}` | 기존 카드를 보존하고 새 추천 안내 |
| 설명 입력 한도 초과 | 413, `{"detail":"payload too large"}` | 선택 ID와 필요한 입력만 전송 |
| 설명 서비스 장애 | 502, `{"detail":"AI explanation unavailable"}` | 카드의 규칙 사유 표시 |
| 카탈로그 장애 | 503, `{"detail":"benefit database unavailable"}` | 대화 보존, 같은 누적 답으로 재시도 |
| 벡터 검색 장애 | 200, searchStatus가 unavailable | 규칙 기반 결과를 표시 |

## 게스트 전용·저장 제외 (해커톤)

모든 조회는 `saved: false`다. `/api/me/profile`의 PUT/DELETE 계약과 DB-05 회원 저장은 폐기했다. 해당 라우트는 제공하지 않으며 404다. 브라우저는 Authorization 헤더를 보내지 않는다. 로그인/저장 동의 화면도 구현하지 않는다. 모델의 save_profile 같은 쓰기 요청은 허용 의도 검증에서 거부한다.

## CHAT-07 · /api/chat 확장 (기존 예시보다 우선)
ChatState에 선택적 focusedBenefitId, comparisonIds, lastIntent를 둔다. 이전 원문 대신 검증 가능한 문맥만 사용한다. question에도 recommendation을 포함할 수 있다. 정보 요청에는 설명과 검증된 참조 항목을 포함하고 다른 분야로 넘어갈 때 후보를 바꾼다. results의 빈 배열은 관련 후보 없음이며 검색 원문 유무(searchStatus)와 독립이다. 신청은 카탈로그 링크로만 이동한다.

- ChatState.recentTurns는 최근 6턴 이내의 의도와 턴별 최대 2개 혜택 ID만 보낸다. 추가 질문 응답 수는 askedCount로 관리한다. 주제를 변경하면 질문 한도를 새로 적용한다.
- 정보 요청은 kind=results, message, references, recommendation을 반환한다. references는 검증된 대상의 상세 데이터다. 미완료 조건이 있으면 question도 함께 보낸다. 대상이 모호하면 kind=message로 되묻는다. failure는 provider 또는 invalid_response다.
- 필요한 조건이 있는 동안에도 /api/chat은 잠정 목록을 보낸다. /api/recommend/step의 question 응답은 질문만 유지한다. 카탈로그 guide의 aliases와 steps는 검색 표현과 신청 안내다. SQL 005 적용 후 시드를 갱신한다.
- GET /api/official?topic=장학금&scope=seoul은 수동 조회 전용이다. 허용 주제 39개만 검색한다. MySQL imported_benefits에서 전국·요청 지역을 대상으로 대학생 및 청년 관련 항목을 우선하고 제목·링크 중복을 제거해 5개까지 반환한다. source, period, modified는 수집 데이터의 선택 필드다. 로컬 일치 항목이 없고 승인 키가 있을 때만 허용 주제를 정부24 serviceList에 전달하고 1페이지의 최대 100개 중 중앙 기관 또는 요청 지역과 일치하며 정부24 HTTPS 링크가 있는 결과를 5개까지 반환한다. status는 ok, empty, unavailable 중 하나다. results의 name, provider, url, checked는 참고용이며 신청 가능 판정에는 쓰지 않는다.

## CHAT-10 입력 복구와 답변 표시
잘못된 답변은 HTTP 200 question과 validation 블록으로 반환한다. 현재 질문, 프로필, 검색 범위와 추천은 보존한다. 같은 질문에서 연속 오류가 나면 예시와 건너뛰기를 강조한다. 모델 장애는 fallback으로 구분한다. blocks는 서버가 검증한 유형과 데이터만 포함하며 message는 호환용으로 유지한다. 지원구간은 기존 1~10 정수와 2027학기 가~마를 구별한다. 공식 조건을 확인하지 않은 사업의 판정은 보류한다.

## DATA-11 대화형 공식 자료
POST /api/chat의 선택 필드 official은 최대 3개다. 각 항목에는 id, name, provider, source, checked, url이 있고 원문에 따라 area, summary, target, criteria, benefit, period, documents, forms, method, notice, check가 있다. check는 일부 항목의 일치 여부이며 recommendation의 자격 상태나 개수에 합산하지 않는다. officialFocus는 목록 상태 list 또는 출처와 외부 ID의 조합이다. 현재 DB와 지역을 다시 대조한 공고만 사용한다. 외부로 대화나 프로필을 보내 공고를 조회하지 않는다.

## KU-01
POST /api/chat의 선택적 탐색 범위와 장학금 목록을 사용해 미완성 프로필로 탐색한다. GET /api/scholarships/{id}는 학교 공고와 관련 마감 정보를, POST /api/scholarships/updates는 관심 ID와 분류에 맞는 최신 공개 정보를 반환한다. 서버는 사용자 구독을 저장하지 않는다.

`state.explore`는 school 또는 public이며 생략 시 기존 기본 정보 흐름이다. schoolIds는 직전 후보 순서, schoolFocus는 선택한 공고다. 학교 응답의 scholarships에는 status, reasons, history, files, estimate, events가 포함된다. estimate는 동일 회차 최근 3년 중 최소 2개 연도의 공지일이 60일 이내에 모일 때만 제공한다. 3개 연도의 편차가 30일 이내면 높음, 나머지는 보통이다. 중앙일과 관측 범위는 예상 공지 시기이며 신청 기간으로 사용하지 않는다. events.at은 한국 현지 시각(분 단위)의 확정 마감이다. 새 회차나 수정된 원문은 검토 전까지 이전 신청 링크와 확정 일정을 내린다.

updates 요청은 ids 최대 60개와 tags 최대 12개다. 관심 분류는 검토된 사업 및 최근 90일의 제목·게시판 일치 공고에 적용한다. changed는 변경 비교용 문자열이다. 브라우저가 방문·탭 복귀·활성 중 15분 간격으로 다시 조회한다. 알림은 미확인 일치 공고와 변경된 관심 사업, 남은 7일 이내 확정 일정이다. 미리보기는 실제 알림과 구분한다.

## KU-02 · V6
학교 대화에서 state.schoolIds, schoolFocus는 유형별 후보와 선택 항목이다. preferences는 상담 선호, offer는 public 또는 watch 제안이다. yearLevel은 1~4, 초과학기는 extraSemester로 구분한다. 응답의 actions는 후속 질문, watchIds는 명시적으로 관심 추가를 요청한 대상이며 웹이 기기에만 반영한다. 신청 상태(status)와 개인 조건(eligibility), 과거 마감(deadline), 근거(estimate, history)를 분리한다. 공공 검색 동의는 현재 상담에만 적용한다. 캘린더 계약은 종료한다.

## V7 · 모델 기반 상담

온라인 `POST /api/chat`에서는 이 절이 앞선 응답 예시보다 우선한다. `onboard`, `message`, `continue`, `confirm` 모두 같은 검증을 통과해야 한다.

- 요청 `history`는 선택 사항이다. 최근 성공한 대화 최대 6쌍만 전송한다. 각 쌍은 `user` 최대 1,000자와 `assistant` 최대 2,400자다. 모델에는 각 500자와 750자까지 제공한다. 개인정보를 포함한 발화는 피하며 연락처와 날짜 형태의 문자열은 일부 마스킹한다.
- 성공 시 `generated=true`, `paragraphs=[{text, sourceIds}]`, `sources=[{id,name,url}]`을 반환한다. 1~5문단이며 문단당 최대 600자다. `message`는 문단을 빈 줄로 연결한 최대 2,400자이다. 출처 ID는 해당 응답 안에서만 유효하다. `assistantMessage`와 `blocks`를 표시하지 않는다.
- 모델의 제안은 문단과 선택 예시뿐이다. 서버가 공식 링크와 카드, 자격 판정, 후속 동작, 관심 추가 대상을 결정한다. 질문이 있으면 마지막 문단이 `question.prompt`다. 예시 검증에 실패하면 해당 예시만 제외한다.
- 초안 검증을 통과하지 못하면 남은 시간 내 동일한 공식 자료로 한 번 재작성하고 다시 검증한다. 검증 실패한 원문을 모델에 다시 보내지 않는다. Gemini HTTP 502·503·504 또는 짧은 Retry-After가 있는 429는 원래 제한 시간 안에서 한 차례만 재전송한다. 추가 호출 비용이 발생할 수 있다.
- 최종 생성 실패 시 HTTP 200과 `kind=fallback`, `failure=provider|invalid_response`, 빈 `message`, 요청 당시 `state`만 반환한다. 웹은 실패한 턴을 이력에 넣지 않고 재시도한다. 잘못된 요청은 422, DB 조회 실패는 503이다. 중지 시 브라우저 요청을 취소하며 이미 시작된 모델의 연산 중단은 보장하지 않는다.

## V8 · 주제별 상담
POST /api/chat은 state.activeTopicId와 state.topics에 최근 탐색 조건과 선택 ID만 보관한다. 요청 resumeTopicId는 이전 주제 재조회용이다. 응답 topicRelation, searchConstraints, resultGroups, searchStatus, evidence, components, suggestedActions는 기존 계약에 추가한다. 외부 자료는 자격 판정에 사용하지 않는다.

- 주제는 장학금·전자기기·교통비·주거·생활비·취업·교육·건강·문화·기타로 구분한다. 브라우저가 최근 6개 주제별로 검색 조건과 선택 상태를 전달한다. 같은 분류의 새 검색은 해당 분류를 갱신한다. 프로필은 공통이며 미결 동의는 복원하지 않는다.
- topicRelation은 continue, refine, switch, resume, clarify, aside, compound로 구분한다. 복합 질문은 주제 두 개까지 다루며 secondaryTopic과 secondary로 두 번째 후보를 표시한다.
- resultGroups에는 후보 ID를 open(기간과 자격 충족), review(접수 중 자격 확인 필요), upcoming(예정), forecast(과거 이력 기반 예상), past(마감), alternative(조건 차이), excluded(불충족), unverified(미확인)로 나눈다. matchNote는 조건 차이를 설명한다.
- searchStatus는 not_requested, disabled, ok, empty, unavailable 중 하나다. evidence는 참고 원문이고 sources는 실제 문단이 인용한 자료다. components에는 비교·준비물·신청 순서·두 번째 주제 요약을 담는다. 외부 검색 실패와 답변 생성 실패는 분리한다.

## V9 · 통합 혜택 탐색
POST /api/chat은 기존 JSON을 유지하며 선택적으로 application/x-ndjson 진행 이벤트와 최종 검증 결과를 제공한다. subject, searchSummary, evidenceStatus, programs, relatedBenefits, matchReasons, missingConditions, alternatives, programHistory, nextOpportunity를 선택 필드로 확장한다. 내부 검색 계획은 반환하지 않는다.

클라이언트가 `Accept: application/x-ndjson`을 보내면 한 줄에 JSON 객체 하나를 읽는다. 중간에는 `{"stage":"compose"}`처럼 실제 진행 단계만 전송한다. 마지막 줄은 검증된 `turn` 또는 숫자 `error`(422, 503, 500)다. 연결이 먼저 끊기면 실패로 처리하고 이전 카드를 보존한다. HTTP 200만으로 성공을 판단하지 않는다. 모델의 초안은 전송하지 않는다.

## V10 · 기존 POST /api/chat 선택 필드

- education.majorTrack은 심화전공·이중전공·융합전공·미정 중 하나다. additionalMajor는 최대 60자다.
- 주제별 검색 상태는 excludedTerms, requiredTerms와 availability(eligible, open, upcoming, all)를 포함한다. eligible은 규칙 충족 및 접수 중, open은 접수 사실만 요구한다. 이 상태를 다음 요청에 돌려준다.
- resultGroups는 open, review, upcoming, forecast, unverified, alternative, past, excluded로 분리한다. 학교·공공 카드의 resultGroup과 같은 기준이다. secondaryTopic과 secondary는 복합 질문의 두 번째 주제와 후보, searchSummary.departmentBoard는 해당 학과 게시판 수집 범위를 나타낸다.
- 학교 카드의 criteriaEvidence는 필드별 quote와 source로 구성된다. 원문 링크는 기존 history와 files를 사용한다. 원문 인용문을 필수 자격으로 취급하지 않는다.
- JSON과 NDJSON 최종 turn의 failure가 rate_limit이면 retryAfter 초 이후 재시도한다. unavailable은 공급자 일시 장애다. 이전 대화와 카드는 유지한다. 날짜나 금액이 포함된 문단은 하나의 혜택 자료에 연결한다.

## V11 · 채팅으로 학업 조건 확인

- 같은 `POST /api/chat`에서 부족한 값 하나를 `kind=question`으로 돌려준다. `question.field`와 `state.academicField`는 `majorId`, `yearLevel`, `majorTrack`, `additionalMajor` 중 하나다. 최초 탐색 질문은 `state.query`에 유지된다.
- 채팅 입력과 학과 자동완성 선택은 `action=message`와 답변 문자열로 보낸다. `action=continue`는 해당 조건만 `academicSkipped`에 기록한다. 필요하면 원래 질문을 다시 시작해 건너뛴 조건을 확인할 수 있다.
- 여러 조건이 명시되면 한 번에 검증하고 다음 누락 조건만 질문한다. 학번은 학년으로 추정하지 않는다. 초과학기는 학년과 별도이며 전공 유형은 심화전공·이중전공·융합전공·미정이다. 학과 ID는 서버가 공식 명칭과 대조한다.
- 학교별 자격을 보장하지 않는다. `searchSummary.departmentCoverage`는 해당 학과의 전체 등록 게시판 중 48시간 내 수집 성공 수를 표시한다. `departmentBoard`는 모두 성공해야 참이다. `departmentMatch`는 학과 관련 후보라는 뜻이며 참여 자격과 별개다. 접수 중이어도 자격이 확인되지 않으면 `review`에 남긴다.
