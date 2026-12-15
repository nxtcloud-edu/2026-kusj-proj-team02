# 돈드림

[팀원별 기여 내역과 대표 커밋](docs/TEAM.md) · [작업 기록](docs/TASKS.md)

대학생이 대화로 조건을 확인하고, 지원금·혜택 추천과 공식 신청 경로를 3분 안에 확인하는 서비스입니다.

## 현재 구성

| 구성 | 기술·역할 |
|---|---|
| 웹 | React 19·TypeScript·Vite, 소개 `/`와 체험 `/app/` |
| API | EC2 FastAPI, 대화 제어·결정론적 자격 판정·코사인 검색 |
| 데이터 | 기존 RDS MySQL 8.4.11, 혜택·규칙·공식 원문·JSON 임베딩 |
| 수집 | 같은 EC2의 공식 URL allowlist 크롤러·Titan 임베딩 |
| AI | 기존 Lambda에서 Gemini(기본) 또는 Bedrock 중 하나만 선택, 제한된 의도 해석·근거 설명 |
| 배포 | S3 소개 페이지, Amplify 수동 HTTPS 호스팅, API Gateway HTTPS 진입점 |

2026-12-08 해커톤 제한에 따라 로그인·프로필 영구 저장과 금지된 AWS/CI 서비스는 제외했습니다. 지역은 us-east-1, AWS 자격 증명은 기존 IAM 역할을 사용합니다. 기존 DB 비밀번호는 별도 보호 환경 파일로 전달합니다. 상세 기준은 [AGENTS.md](AGENTS.md)와 [배포 문서](docs/DEPLOYMENT.md)입니다.

## 개발·검증

```bash
npm ci
npm run dev
npm run verify
```

MySQL/API 준비와 Python 통합 검증은 [개발 가이드](docs/DEVELOPMENT.md)를 따릅니다. `npm run verify`만으로 RDS·선택 AI 공급자 실동작을 검증했다고 간주하지 않습니다. API 주소가 없는 웹은 명시적인 오프라인 시연입니다.

## 구현 기준

- [범위](docs/MVP_SCOPE.md), [설계](docs/ARCHITECTURE.md), [API 계약](docs/API.md)
- [담당 작업·완료 상태](docs/TASKS.md), [팀](docs/TEAM.md), [소스 경계](docs/REPOSITORY_ARCHITECTURE.md)
- [Figma 없이 구현하는 화면 자료](docs/design/README.md), [화면 명세](docs/SCREEN_DESIGN_BRIEF.md)

모델은 허용된 의도와 명시 조건을 제안합니다. 서버가 검증하고 사용자가 조건을 확인한 뒤 기존 기능을 실행합니다. 모델은 자격·공식 URL·DB를 임의 변경하지 못합니다. 게스트 조건과 대화 이력은 서버에 저장하지 않습니다.

모델이 생성한 예시 답변은 서버 검증 후 입력창 위 배지로 제공하며, 선택해도 자동 적용되지 않습니다. Lambda는 `AI_PROVIDER=gemini|bedrock` 중 하나만 호출하며 기본값은 Gemini입니다. 키와 모델 ID는 서버 환경 변수로 설정하고, 호출 실패 시 다른 공급자로 전환하지 않습니다. 로컬에서 어댑터와 대화 경계를 검증했으며 실제 모델 품질·지연·비용은 미검증입니다. 과거 Figma 이미지의 계정·저장 화면은 해커톤 구현 범위에서 제외합니다.

기준 저장소: [nxtcloud-edu/2026-kusj-proj-team02](https://github.com/nxtcloud-edu/2026-kusj-proj-team02). 실제 AWS 배포·공개 링크 검증은 별도 남아 있습니다.
