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
