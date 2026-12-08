# API 명세

기준 구현: `services/api/src/dondream_api/api/`

## 공통

- Base path: CloudFront 동일 출처 또는 로컬 `http://localhost:8000`
- Content-Type: `application/json`
- 인증: `Authorization: Bearer <Cognito access token>` 선택
- 게스트 요청은 추천·AI 설명을 사용할 수 있지만 프로필을 저장하지 않는다.

## `POST /api/chat` · 현재 웹의 대화 계약

상태 없는 조회 API다. 요청 body에 사용자 ID·판정·URL·권한을 받지 않는다. 전체 대화 원문 대신 현재 발화와 확인된 조건만 전달한다.

```json
{"action":"message","message":"재학생이고 만 23세, 대한민국 국적이에요","state":{"profile":{},"query":"","sort":"recommended","filters":{}}}
```

- action: `message`(자연어 해석), `confirm`(화면에서 검토한 proposal 적용), `continue`(현재 구현의 구조화 입력 복구 경로; 아래 승인 설계에서는 예시 배지 선택에 사용하지 않음).
- message: 자연어 요청에서 필수, 공백 불가, 최대 1,000자. query는 300자 이하.
- state: profile(부분 입력), query, sort, filters. 기본/추가 필드의 enum·범위는 단계 API와 동일하며 null은 미응답으로 취급한다. age는 정수 14~100, 모름을 지원하지 않는다. 기본 학적·국적은 unknown 가능.
- 응답: `kind`, `state`, `message` 및 필요한 `question`, `proposal`, `recommendation`만 반환한다.

| kind | 처리 |
|---|---|
| question | 기본 정보 또는 기존 규칙이 선정한 추가 질문. question.field/prompt/canSkip/benefitCount |
| confirm | 기존 state 보존. proposal의 조건을 확인 카드에 표시하고 사용자가 확인하면 action=confirm으로 보냄 |
| results | recommendation에 기존 결과·근거·정렬·필터 계약을 담음 |
| message | 사용법·범위 밖 요청·대상 불명확 안내. 기존 조건 보존 |
| fallback | 모델 장애·잘못된 도구/스키마/발화 인용. 기존 state와 현재 question 보존, 선택형 continue 또는 동일 발화 재시도 |

confirm/continue는 인증·동의 증명이 아니다. 입력 조건에 따른 공개 혜택 조회만 수행하며 저장·삭제 API를 호출하지 않는다. 자연어 필터는 최신 결과를 새 응답으로 표시한다. 과거 응답의 필터·카드는 유지한다. 혜택 설명은 현재 규칙으로 재평가한 별도 응답이다.

[재생 가능한 자연어 대화 fixture](../services/api/tests/fixtures/chat-contract.json)는 고정 모델 의도를 사용한 실제 HTTP 응답이며 API 테스트에서 게스트·로그인 사용자 모두 재생한다. 실제 모델 이해 품질의 증거는 아니다.

### 서버 내부 모델 계약

기존 Lambda에 task=interpret, message, state, question, 최소 catalog(id/name/category/provider), `TurnIntent` JSON schema를 전달한다. Bedrock은 `interpret_turn` 도구 1개만 요청할 수 있다. action은 recommend/explain/help/reset/out_of_scope, 조건 변경은 profile+quotes, 선택적으로 query/sort/filters/benefitId를 제안한다. 임의 도구명·추가 필드·잘못된 범위·발화에 없는 인용은 실행하지 않는다. 추출 조건은 사용자 확인까지 적용하지 않는다. 동작 결과는 서버가 직접 렌더링하므로 추가 생성 루프가 없다.

오류: 401 인증 오류, 422 body 검증 오류, 503 카탈로그 장애. 모델 실패는 200 fallback이다. 모델은 15초, Lambda 호출은 연결 2초/읽기 18초 제한 및 자동 재시도 0회. 웹은 20초 제한을 유지한다. 전체 지연·동시성은 실 AWS에서 별도 실측한다.

## 예시 답변 생성 · 2026-12-08 승인 설계 및 CHAT-04 구현

현재 `/api/chat` question 응답은 서버가 검증한 `suggestedReplies`를 포함할 수 있다. 생성 실패·시간 초과·유효 후보 0개는 `suggestedReplies: []`로 처리하며 직접 입력을 유지한다. 별도 선택형 모드·선택형 전용 화면은 만들지 않는다.

### 질문 응답과 사용자 선택

서버가 결정한 현재 `question`에 `suggestedReplies`를 추가한다. 모델이 공식 자료·검토된 규칙·현재 질문의 문맥을 바탕으로 예시 답변을 생성하고, 서버 검증 후 프론트가 그대로 렌더링한다. 프론트가 질문별 선택지를 하드코딩하지 않는다.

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

- 기존 Lambda에 `task=suggest_answers`를 추가한다. 입력은 서버가 정한 question.field/prompt/canSkip, 허용 enum/범위, 관련 공식 출처 청크·검토된 규칙의 ID와 최소 내용이다. 매 질문마다 공개 웹을 새로 크롤링하지 않고 기존 조사·수집 자료를 사용한다.
- 모델은 구조화된 후보 `{label, text, answerValue, basisIds}`를 제안한다. `answerValue`는 서버가 허용 값·자료와의 대응을 검사하기 위한 내부 필드이며, 사용자 프로필에 적용하거나 프론트 실행 명령으로 전달하지 않는다. `basisIds`는 전달한 근거 ID의 부분집합이어야 한다. 근거가 부족하면 빈 목록을 허용한다.
- 서버는 형식·길이·중복·enum/범위·canSkip·근거 ID를 검증하고, 표현과 answerValue가 불일치하는 후보를 배제한다. 자연어 의미 정합성은 별도 한국어 평가가 필요하며 스키마 검사만으로 보장하지 않는다. 새로운 URL·도구 실행·수집 항목·자격 주장을 예시에 담지 않는다.
- 질문이 확정된 뒤 생성하므로 해석과 합쳐 1회 호출한다고 약속하지 않는다. 자연어 턴은 해석 최대 1회 + 예시 생성 최대 1회, confirm으로 다음 질문이 생긴 턴은 생성 최대 1회다. 질문이 없으면 생성하지 않는다. 별도 에이전트·서버·생성 재시도 루프는 추가하지 않는다.
- 생성은 남은 요청 시간 예산 내에서만 실행한다. 실패·시간 초과·유효 후보 0개면 `suggestedReplies: []`로 정상 질문을 반환한다. 웹의 기존 20초 제한을 무시하고 기존 15초 모델 호출을 단순히 두 번 직렬 실행하지 않는다. 하위 타임아웃·취소 전달과 실제 p95/비용은 CHAT-04·CHAT-02에서 검증한다.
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
- 기본 정보 누락·잘못된 값은 422, DB 조회 실패는 503이다. 재시도는 같은 누적 답으로 요청한다. 기존 폼은 아래 단일 호출 계약을 사용한다.

## `POST /api/recommend`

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
- `evidence[]`: pgvector로 찾은 공식 원문 청크
- `source`: 현재 `rds-pgvector`
- `saved`: 조회 응답은 항상 false

상태 우선순위는 `eligible → needs_review → ineligible`이며 벡터 유사도는 같은 상태 안의 순서에만 영향을 준다.

오류:

- `401`: Cognito access token이 유효하지 않음
- `422`: 요청 schema 오류
- `503`: 혜택 DB를 사용할 수 없음

## `POST /api/ai/explain`

요청은 `profile`, 최대 10개의 `results`, 선택적 `evidence`를 포함한다. payload는 20,000자 이하로 제한한다.

응답:

```json
{"explanation":"...","model":"..."}
```

오류:

- `401`: token 오류
- `413`: payload 제한 초과
- `422`: 요청 schema 오류
- `502`: Lambda·Bedrock 설명 실패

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

**규칙 배포** — 검수한 정책은 database/seeds/001_benefits.sql의 RDS 시드로 관리한다. 마이그레이션 후 저장소 루트에서 `PYTHONPATH=services/api/src DATABASE_URL=… python tooling/scripts/export-catalog.py`로 웹 스냅샷을 생성한다. CI의 DB 통합 테스트는 활성 행 전체를 스냅샷과 비교한다. 로컬에서는 같은 명령에 `--check`를 붙여 검사한다. 운영 DB에 직접 변경한 정책은 배포용 시드에도 반영한다.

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
| 인증 헤더 오류 | 401, `{"detail":"invalid authorization"}` | 로그인 갱신 또는 게스트 선택 |
| 잘못된 입력 | 422, detail 배열의 loc·msg·type | 해당 입력에 오류 표시 |
| 설명 대상 공고가 사라짐 | 422, `{"detail":"unknown benefit id"}` | 기존 카드를 보존하고 새 추천 안내 |
| 설명 입력 한도 초과 | 413, `{"detail":"payload too large"}` | 선택 ID와 필요한 입력만 전송 |
| 설명 서비스 장애 | 502, `{"detail":"AI explanation unavailable"}` | 카드의 규칙 사유 표시 |
| 카탈로그 장애 | 503, `{"detail":"benefit database unavailable"}` | 대화 보존, 같은 누적 답으로 재시도 |
| 벡터 검색 장애 | 200, searchStatus가 unavailable | 규칙 기반 결과를 표시 |

## 프로필 저장·삭제 합의안 (DB-05 · BE-MS-02 구현 계약)

모든 추천과 설명 조회는 게스트·로그인 모두 저장 0건이다. 아래 쓰기 경로는 후속 구현용이다. 프론트의 저장 버튼은 두 작업의 통합 검증 이후 연결한다.

| 동작 | 요청 | 성공 |
|---|---|---|
| 명시적 저장 또는 교체 | `PUT /api/me/profile`, 인증 필수. 예시 본문 `{"consent":true,"profile":{"age":23,"studentStatus":"enrolled","citizenship":"KR"}}` | 200 `{"saved":true}`. 같은 입력의 재시도는 한 행으로 수렴 |
| 저장 철회 및 삭제 | `DELETE /api/me/profile`, 인증 필수, 본문 없음 | 204 빈 본문. 이미 삭제한 경우도 동일 |

- 서버는 검증된 access token의 sub로 사용자를 식별한다. 본문에 사용자 ID를 받지 않는다. 게스트·무효 토큰은 401, 저장 동의가 없거나 false이면 422, 저장소 장애는 503이다.
- 저장 범위는 사용자에게 미리 보여 준 프로필이다. 기본 3개 필드와 사용자가 선택해 보낸 incomeBracket, gradeScore, housing, ownsHome, participatingRegion만 허용한다. 미응답·unknown은 생략하며 false와 0은 보존한다. 기존 값을 교체하므로 이번에 제외한 선택 항목도 제거한다.
- 서버는 동의 시각·동의문 버전을 프로필과 같은 트랜잭션으로 기록한다. 검색어, 대화 원문, JWT, 추천 결과는 프로필에 저장하지 않는다. 본문에 정의 밖의 필드가 있으면 422로 거부한다.
- 삭제는 본인 프로필·동의 정보와 연결된 저장 혜택을 한 트랜잭션으로 제거한다. 로그아웃·새 대화는 탭 상태를 비우며 서버 삭제는 사용자의 삭제 동작으로 수행한다.
