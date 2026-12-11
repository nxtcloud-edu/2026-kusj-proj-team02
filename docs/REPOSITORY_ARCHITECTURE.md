# 저장소 구조

## 현재 경계

| 경로 | 책임 |
|---|---|
| apps/web/src/pages | 소개·대화·추천 화면 |
| apps/web/src/domain | 타입·공식 카탈로그 스냅샷·오프라인 규칙 |
| apps/web/src/shared | API 클라이언트·공용 UI (인증 모듈 없음) |
| services/api/src/dondream_api/api | HTTP·입력/응답 계약 |
| services/api/src/dondream_api/services | 대화 제어·추천·임베딩·Lambda 호출 |
| services/api/src/dondream_api/domain | 결정론적 판정·점수·허용 의도 |
| services/api/src/dondream_api/repositories/mysql.py | MySQL 조회·코사인 검색 |
| services/crawler | 공식 원문·청크·임베딩 적재, 독립 DB 연결 |
| services/ai-explainer | Gemini/Bedrock 단일 선택 어댑터·의도/설명 검증 |
| database/migrations | MySQL DDL, 버전·체크섬 적용 |
| database/seeds | 사람이 검토한 초기 규칙·공식 링크 |
| infrastructure/local | 독립 MySQL 8.4와 API Compose |
| infrastructure/docker | API 이미지, 로컬 검증용 |
| infrastructure/aws | 기존 자원의 수동 운영 안내 |
| tooling/scripts | 구조·데이터·스킬 검사, runtime config, 카탈로그 동등성 |
| docs/design | 화면 이미지·구현 명세, 폐기 화면은 역사 자료로 구분 |

## 의존성

API는 `api → services → domain/repositories`, 웹은 `pages → domain/shared` 방향을 따른다. Domain은 DB/AWS/FastAPI를 import하지 않는다. API와 crawler는 서로 구현을 import하지 않는다. 언어 간 경계는 HTTP·JSON·DB 계약과 통합 테스트로 검증한다. 소비자가 실제 둘 이상이 되기 전 범용 shared 패키지를 만들지 않는다.

MySQL 연결 코드는 API와 독립 실행되는 crawler에 각자 두며 HTTP·공식 카탈로그 계약을 공유한다. PostgreSQL 호환 shim이나 두 DB 동시 지원을 추가하지 않는다. 게스트 프로필 테이블·저장 서비스는 없다.

## 실행과 설정

- 웹 공개 설정은 `apps/web/public/config.js`와 배포 후 `apps/web/dist/config.js`의 apiBaseUrl 하나다.
- API/crawler 예시 환경은 각 서비스 `.env.example`; 실제 DB 비밀번호는 저장소 밖 권한 600 환경 파일로 관리한다.
- AWS SDK는 기존 역할의 credential chain을 사용한다. 새 IAM·Access Key·Secrets Manager 의존성 없음.
- MySQL 원격 연결은 DATABASE_SSL_CA로 서버 CA·호스트를 검증한다.
- CI/CD 워크플로는 없으며 검증과 배포를 수동 실행한다. Terraform state로 공유 실습 자원을 관리하지 않는다.

## 검증

npm run verify, Python 단위/HTTP 계약, MySQL 통합(카탈로그 동등성·DB 제약·최신 공식 근거·중복 제거), crawler 출처별 트랜잭션, 390/1440px 화면을 확인한다. 자세한 명령은 DEVELOPMENT.md, AWS 실동작은 DEPLOYMENT.md를 따른다.

## 자연어 대화와 예시 답변

`AppPage.tsx → /api/chat → services/conversation.py → recommendations.py`가 실행 경로다. 자연어 의도는 기존 Lambda의 Gemini/Bedrock 선택 어댑터를 통해 받고 서버에서 허용 목록·스키마·인용·카탈로그를 검증한다. `AI_PROVIDER`는 한 공급자만 고르며 기본값은 Gemini, 자동 fallback은 없다. 상태는 탭 메모리에만 있다. 별도 MCP 서버는 만들지 않는다.

모델 생성 `suggestedReplies` 배지는 CHAT-04에서 API·Lambda·웹에 구현했다. 입력창 위에 렌더링하며 선택 시 입력 초안만 채우고 수정·전송·조건 확인을 거친다. 기존 별도 선택형 UI는 제거했다. Lambda는 `AI_PROVIDER`로 Gemini(기본) 또는 Bedrock을 선택하고 한 번에 하나만 호출한다. 실제 모델 품질은 공급자별 라이브 검증 전까지 미확인이다.
