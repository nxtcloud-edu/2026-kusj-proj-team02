# 계획 준수·추천 알고리즘 검토

검토일: 2026-12-07

## 현재 구현 기준

ALG-01~07과 BE-MS-01이 반영된 백엔드 기준이다. [작업표](TASKS.md)는 담당·상태·선행 조건, [API 계약](API.md)은 요청·응답과 실패 처리, [화면 설계](SCREEN_DESIGN_BRIEF.md#대화형-혜택-탐색-변경-계획)는 프론트 구현 기준을 관리한다.

| 단계 | 현재 구현 | 확인 근거 |
|---|---|---|
| 기본 정보와 추가 질문 | 전체 활성 공고를 현재 답변으로 평가하고 탈락하지 않은 후보의 미응답 필드를 모은다. 영향받는 공고가 가장 많은 필드 하나를 묻는다. 명시적으로 건너뛴 필드는 다시 묻지 않는다. | [대화 서비스](../services/api/src/dondream_api/services/recommendations.py) · [대화 예시](../services/api/tests/fixtures/conversation-contract.json) |
| 판정·추천순 | 규칙이 상태를 정하고, 점수는 같은 상태 안의 추천순을 정한다. | [판정](../services/api/src/dondream_api/domain/eligibility.py) · [점수](../services/api/src/dondream_api/domain/ranking.py) |
| 공식 근거·AI | 현재 공식 URL의 최신 성공 문서에서 중복 청크를 제거한다. 서버가 판정을 다시 계산하고 Lambda가 규칙 사유를 조합한다. | [검색 SQL](../services/api/src/dondream_api/repositories/postgres.py) · [설명 출력](../services/ai-explainer/src/core.mjs) |
| 회귀 검증 | 프로필·질의 22개에 기대 판정과 1순위를 지정하고, 대화 HTTP 계약과 DB·오프라인 스냅샷을 별도로 비교한다. | [기대 결과](../services/api/tests/fixtures/ranking.csv) · [HTTP 계약 테스트](../services/api/tests/test_api_contract.py) · [DB 테스트](../services/api/tests/test_postgres_integration.py) |

### 통합 단계에 남은 일

- 프론트는 승인된 누적 대화·결과별 필터·상세 복귀를 실제 브라우저에서 연결하고 검증한다. 세 기기와 키보드 검수는 INT-03·04에서 기록한다.
- BE-YS-03에서는 규칙·기준일을 고정해 서버와 웹의 경계 판정을 비교한다. DB-04에서는 검색 SQL 실행 계획과 지연시간을 실측한다. 운영 질의에서 임계값의 적합성은 아직 검증 대상이다.
- 로그인 프로필 쓰기·삭제는 DB-05와 BE-MS-02, 실 AWS 경계와 접근 가능한 발표 URL은 배포·통합 작업에서 검증한다.

## 알고리즘 설계와 구현

### 1. 후보 생성

대화 경로의 후보는 활성 공고 전체다. 한 공고 안의 같은 필드와 공고 사이에 겹치는 질문을 병합한다. 질문 결정과 최종 반환의 경계는 [API 명세](API.md)를 따른다.

- RDS에서 `is_active = true`이고 공식 URL과 기준일이 있는 혜택만 불러온다.
- 검색어가 있으면 pgvector로 근거를 찾되 혜택 후보 자체를 삭제하지 않는다. 의미 검색 실패 시에도 규칙 추천은 유지한다.

### 2. 자격 상태

- hard rule 하나라도 실패하거나 공고가 종료되면 `지원 어려움`이다.
- 실패는 없지만 규칙 부재, unknown, manual check, 시작 전 조건이 있으면 `확인 필요`다.
- 모든 필수 규칙이 명확히 충족되고 신청 가능할 때만 `지원 가능`이다.

### 3. 상태 내 추천 점수

| 항목 | 기본 가중치 | 산정 원칙 |
|---|---:|---|
| 자연어 의미 관련도 | 40 | 임계값을 통과하고 전체 top-k에 남은 혜택별 고유 청크 중 최고 유사도 |
| 조건 충족도 | 25 | 충족 규칙 비율과 알려진 입력 비율 |
| 마감 긴급도 | 15 | 신청 중인 혜택의 남은 일수, 종료 공고는 0 |
| 데이터 최신성 | 10 | `verifiedAt` 경과일 기반 감점 |
| 규칙·데이터 완전성 | 10 | 필수 필드·규칙·출처·서류 완전성 |

- 검색어가 없거나 검색 장애가 발생하면 의미 관련도를 제외한 나머지 값을 100점으로 정규화한다.
- 점수는 같은 상태 안에서만 순위를 결정한다.
- 동점은 `마감 임박 → 최근 확인 → 이름 오름차순 → slug`으로 고정한다.
- API는 총점과 항목별 `scoreBreakdown`을 반환한다.

### 4. 정렬·필터

- 정렬: 추천순, 마감 임박순, 최근 확인순.
- 필터: 판정 상태, 혜택 분야, 신청 상태(진행/예정/마감), 제공 기관.
- 필터는 판정 결과를 변경하지 않고 결과 집합만 좁힌다.
- API는 적용 조건과 필터 전후 건수를 반환한다. 클라이언트는 빈 필터와 기본 정렬로 초기화한다.

### 5. AI 설명

- 상위 결과, score breakdown, 중복 제거된 공식 근거만 Lambda로 보낸다.
- AI는 상태·점수·마감·URL을 변경할 수 없다.
- 검색 실패 시 AI는 벡터 근거가 없음을 알고 규칙 근거만 설명한다.

## 이전 검토 기록

[ALG 구현 전 검토 원문](https://github.com/what-is-team-name/minse-tv/blob/55bdc0161482e699479dc56b522e95e89bf4067a/docs/PLAN_COMPLIANCE_REVIEW.md)은 당시 점수 부재, 중복 청크, 검색 장애 구분, 회귀 사례 부족을 기록한다. [ALG 구현 커밋](https://github.com/what-is-team-name/minse-tv/commit/0c67dde614f915a9ba10996ba3dc98452aa34264)과 [API 계약 커밋](https://github.com/what-is-team-name/minse-tv/commit/180a813ce7ab81395aa022632c8614881e853527)이 후속 변경이다.

## 자연어 대화 후속 기준 · 2026-12-08

ALG-01~07의 규칙·점수·검색 원칙은 유지한다. CHAT-01은 그 위에서 자연어 도구 요청을 검증한다. 원문 인용은 추출 근거 확인이며 의미 정확성 보장이 아니다. 확인 카드·범위 검증·허용 동작·서버 렌더링을 함께 사용한다. 모델이 반환한 상태/점수/URL/쓰기 명령은 스키마에 없다.

회귀 검증은 `test_chat.py`, Lambda `conversation.test.mjs`, `AppPage.test.tsx`에서 조건 확인, 위조 도구·인용·범위, 0/false/unknown, 필터, 설명, 초기화·늦은 응답, 모델 장애 복구를 검사한다. 실제 Bedrock의 한국어 추출·도구 선택 정확도와 공격 발화 평가는 mock 검사와 별개다.
