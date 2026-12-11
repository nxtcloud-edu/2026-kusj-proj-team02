# 프로젝트 작업 기준

AGENTS.md와 docs/MVP_SCOPE.md, docs/TASKS.md를 먼저 읽고 본인 진행 기록과 실제 diff를 비교한다. 최신 사용자 제약이 과거 설계보다 우선한다.

- 서비스: 대학생 맞춤 혜택 탐색, 대화→조건 확인→규칙 추천→공식 신청 경로.
- React 19·TypeScript·Vite, EC2 FastAPI, 기존 RDS MySQL 8.4.11, AI 공급자를 선택하는 기존 Lambda.
- MySQL JSON 임베딩 + API 코사인 검색. 검색/AI가 자격 상태나 공식 URL을 결정하지 않는다.
- 로그인·회원 저장 제외. 게스트 상태는 탭 메모리와 요청에만 존재한다.
- 공식 자료를 근거로 모델이 제시하는 예시 답변 배지는 API·Lambda·Web에 구현했다. 사용자가 선택해 입력을 보완한 뒤 직접 수정·전송하며, 별도 선택형 모드는 없다. Lambda의 선택 공급자는 Gemini(기본) 또는 Bedrock이며 한 요청에서 하나만 호출하고 자동 fallback은 하지 않는다.
- S3 소개, Amplify 수동 HTTPS 정적 배포, API Gateway→EC2. 모두 us-east-1, Bedrock 선택 시 미국 리전/US 프로필.
- AWS 역할은 기존 SafeInstanceProfile/SafeRole만 사용한다. DB 비밀번호는 보호 환경 파일. Access Key 발급 금지.
- 금지 서비스·인프라 자동화 전체 목록은 AGENTS.md, 수동 배포 절차는 docs/DEPLOYMENT.md를 따른다.
- Figma 없이 docs/design을 사용하되 현재 범위와 역사 이미지의 차이를 확인한다.

검증: npm run verify, API/crawler 단위·계약, 독립 MySQL 통합·migration 재실행, 모바일/노트북 화면. 로컬 Gemini/Bedrock 어댑터 테스트는 실제 모델 호출을 포함하지 않는다. 실제 실행하지 않은 RDS·AI 공급자·배포는 미검증으로 남긴다. 변경·실행 명령·결과·다음 작업은 docs/TASKS.md와 본인 progress에 기록한다.
