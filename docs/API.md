# API 명세

기준 구현: `services/api/src/dondream_api/api/`

## 공통

- Base path: CloudFront 동일 출처 또는 로컬 `http://localhost:8000`
- Content-Type: `application/json`
- 인증: `Authorization: Bearer <Cognito access token>` 선택
- 게스트 요청은 추천·AI 설명을 사용할 수 있지만 프로필을 저장하지 않는다.

## `GET /health`

응답 `200`:

```json
{"status":"ok","service":"dondream-api"}
```

## `POST /api/recommend/step`

대화용 조회 계약이다. 클라이언트는 현재 턴의 확인된 기본 정보와 누적 답변만 전달한다. 서버는 매 호출에서 현재 활성 공고 전체와 검토된 규칙을 읽는다. 서버 세션, 게스트 발화 저장, 로그인 프로필 자동 저장은 사용하지 않는다.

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
- `saved`: 인증 프로필 저장 여부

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
