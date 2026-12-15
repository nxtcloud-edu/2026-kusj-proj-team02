---
inclusion: always
---

# Technology Constraints

## 우선순위

1. 현재 저장소에 이미 동작하는 기술과 명령을 유지한다.
2. 소개 페이지와 체험 서비스는 하나의 정적 빌드로 S3 소개·Amplify HTTPS 수동 배포에 배포한다.
3. EC2 FastAPI가 규칙 판정·RDS 접근·크롤러를 담당한다.
4. MySQL JSON 임베딩과 API 코사인 검색은 공식 원문 의미 검색에만 사용하고 자격 판정은 순수 규칙으로 유지한다.
5. 자연어 의도 해석·짧은 사용자 응답·근거 선택은 기존 Lambda에서 수행한다. `AI_PROVIDER=gemini|bedrock`으로 하나만 선택하며 기본값은 Gemini, 자동 전환은 없다. FastAPI가 도구 요청 검증·조건 확인·실행을 통제하고 자격 판정·공식 링크는 결정론 데이터로 제공한다. 별도 MCP 서버는 현재 추가하지 않는다.

## 저장소 확인 후 채울 값

| 항목 | 실제 값 |
|---|---|
| 패키지 관리자 | npm, pip |
| 프론트엔드 | `apps/web`: React 19 + TypeScript + Vite 다중 진입점 정적 빌드 |
| 백엔드 | Python 3.12 FastAPI |
| 데이터 | RDS MySQL 8.4 + JSON 임베딩 |
| 테스트 | Vitest + Testing Library, node:test, unittest |
| 실제 로컬 대화 실행 | `services/ai-explainer/.env`에 Gemini 키, loopback MySQL 사용, `LOCAL_AI_MODE=gemini PYTHONPATH=services/api/src .venv/bin/python tooling/local-api.py` |
| 로컬 DB | `docker compose --env-file infrastructure/local/.env -f infrastructure/local/compose.yaml up -d db` 또는 개발용 MySQL 8.4 |
| 고정 대역 E2E | `LOCAL_AI_MODE=stub PYTHONPATH=services/api/src .venv/bin/python tooling/local-api.py` 후 Web preview와 `npm run test:e2e:local` |
| lint/typecheck 명령 | `npm run lint`, `npm run typecheck` |
| test 명령 | `npm test`, `PYTHONPATH=services/api/src:services/crawler/src python -m unittest discover -s services/api/tests`, `PYTHONPATH=services/api/src:services/crawler/src python -m unittest discover -s services/crawler/tests` |
| build 명령 | `npm run build`, Docker build |
| 배포 명령/절차 | 수동 배포 · `docs/DEPLOYMENT.md` |
| 현재 서비스 URL | 미확정 |
| 현재 소개 페이지 URL | 미확정 |

에이전트는 실제 파일과 실행 결과 없이 이 표를 추정해서 채우지 않는다.

