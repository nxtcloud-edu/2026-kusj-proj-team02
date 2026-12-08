---
name: dondream-fastapi
description: "돈드림의 FastAPI 요청·응답 모델, 라우터, Cognito 인증, PostgreSQL·pgvector 접근, 크롤러·추천 서비스, Lambda-Bedrock 연동과 백엔드 테스트를 설계·구현·검토할 때 사용한다. BE-MS, BE-YS, ALG, DB 통합 작업에 적용한다."
---

# 돈드림 FastAPI 백엔드

결정론적 자격 판정과 공식 근거의 신뢰 경계를 유지하면서 명시적인 API 계약을 구현한다.

## 먼저 확인

- `services/api/requirements.txt`의 실제 FastAPI·Pydantic 버전
- `docs/ARCHITECTURE.md`, `docs/PLAN_COMPLIANCE_REVIEW.md`
- 승인된 ALG·DB·BE 작업과 담당 경로
- 현재 모델, 인증, DB, 검색, Lambda 코드와 테스트

공식 스킬의 최신 API가 현재 고정 버전에 존재한다고 가정하지 않는다. 기능 사용 전 설치 버전과 문서를 확인하며, 스킬을 이유로 의존성을 자동 업그레이드하지 않는다.

## 계약과 구조

- public request, response, error와 evidence를 Pydantic 모델로 명시한다.
- path operation에 성공·오류 상태와 안정적인 `operationId`를 둔다.
- route는 입력·권한·응답 조립, service는 추천·업무 규칙, DB module은 SQL과 transaction을 담당한다.
- 현재 단일 서비스 안에서 책임을 분리하고 마이크로서비스·이벤트 버스·불필요한 DDD 계층을 만들지 않는다.
- 자격 상태는 규칙 엔진만 결정한다. pgvector와 AI가 상태·마감·URL을 변경하지 못하게 한다.
- 벡터 검색 실패와 관련 결과 없음은 다른 상태로 표현하고 규칙 결과는 유지한다.

## 보안·데이터

- Cognito JWT의 signature, issuer, token use와 client 식별자를 검증한다.
- guest 입력은 저장하지 않고 로그인 사용자도 명시적 동의가 있을 때 최소 필드만 저장한다.
- SQL은 parameterized query를 사용하고 transaction 경계를 명시한다.
- 외부 HTTP와 AWS 호출에 timeout, 입력 크기, 오류 분류와 안전한 로그를 둔다.
- secret, token, 전체 사용자 입력과 원문 개인정보를 로그에 남기지 않는다.
- CORS origin과 허용 method/header를 최소화한다.
- 동기 path operation 안의 blocking I/O를 인지하고, 근거 없이 전부 async로 바꾸지 않는다.

## 구현·검증 순서

1. 기대 계약 또는 실패 테스트를 먼저 작성하고 실제 실패를 확인한다.
2. 가장 작은 구현으로 통과시킨다.
3. 경계값, unknown, 인증 실패, DB·검색·Bedrock 실패를 추가한다.
4. `PYTHONPATH=services/api/src:services/crawler/src python -m unittest discover -s services/api/tests`와 관련 테스트를 실행한다.
5. OpenAPI 예시와 프론트 fixture가 실제 응답과 일치하는지 확인한다.
6. 실제 RDS·Cognito·Bedrock을 쓰지 못했으면 mock 통과와 라이브 미검증을 구분한다.

## 자연어 대화 경계

`/api/chat`은 조회 전용이다. 모델의 interpret_turn 요청을 domain/conversation.py로 검증한 뒤 services/conversation.py에서 허용 동작만 실행한다. 조건 변경은 발화 인용과 사용자 확인을 거친다. state/confirm은 인증 또는 저장 동의가 아니다. 신규 도구·DB 쓰기·임의 URL 호출을 프롬프트만으로 허용하지 않는다.
