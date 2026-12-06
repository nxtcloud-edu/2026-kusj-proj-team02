# MVP Tasks

상태: `TODO`, `READY`, `IN_PROGRESS`, `BLOCKED`, `REVIEW`, `DONE`

`DONE`은 코드·검증·통합 상태가 확인된 경우에만 사용한다. GitHub Issues가 준비되면 이 표의 작업 ID를 Issue 제목에 유지하고 Issue를 상태 원본으로 전환한다.

| ID | P | 작업 | 담당 | 상태 | 완료 증거 |
|---|---:|---|---|---|---|
| P0-01 | 0 | 실제 저장소·기술·원격·배포 상태 감사 | 김민세 | DONE | 조직의 빈 `what-is-team-name/minse-tv` 확인, 로컬 프로젝트 생성 |
| P0-02 | 0 | 팀원·담당 경로·작업 분배 확정 | 김민세 | READY | `docs/TEAM.md` 확정 |
| P0-03 | 0 | MVP 화면·데이터·규칙 계약 확정 | 김민세 | DONE | DB 스키마·규칙·API·아키텍처 문서 |
| P0-04 | 0 | 소개 페이지와 `/app` 기본 라우팅 | 김민세 | DONE | `npm run build`, 두 정적 경로 생성 |
| P0-05 | 0 | 공식 출처 기반 데모 데이터 구축 | 김민세 | DONE | 4건, URL·기준일·신청 기간 포함 |
| P0-06 | 0 | 최소 질문 입력 흐름 | 김민세 | DONE | 필수·선택 입력, 예시 입력, 초기화 구현 |
| P0-07 | 0 | 결정론적 자격 판정 엔진 | 김민세 | DONE | JS 6건·Python 3건 테스트 통과 |
| P0-08 | 0 | 결과·근거·마감·신청·서류 UI | 김민세 | DONE | 세 상태 카드·공식 링크 구현 |
| P0-09 | 0 | 빈 결과·오류·불확실 상태 | 김민세 | REVIEW | 필터 빈 상태·API 폴백 구현, 브라우저 검수 필요 |
| P0-10 | 0 | 반응형·접근성·발표 환경 검수 | 김민세 | BLOCKED | 실행 환경의 Chromium 부재로 실제 시각 검수 미완료 |
| P0-11 | 0 | lint/typecheck/test/build 통합 검증 | 김민세 | DONE | `npm run verify`, Python unittest 통과 |
| P0-12 | 0 | AWS 배포 및 외부 URL 검증 | 김민세 | BLOCKED | AWS 자격 증명·Bedrock 모델 접근 필요 |
| P0-13 | 0 | 포스터·QR·3분 데모 시나리오 | 미정 | TODO | 실제 리허설 완료 |
| P0-14 | 0 | 오프라인/장애 대비 데모 백업 | 미정 | TODO | 로컬 실행 또는 녹화본 확인 |
| P0-15 | 0 | EC2·RDS·Lambda·Cognito Terraform | 김민세 | REVIEW | CI `fmt/init/validate` 통과, AWS plan/apply 미실행 |
| P0-16 | 0 | allowlist 자동 크롤링·pgvector 검색 | 김민세 | REVIEW | 코드·스키마 작성, 실 RDS/Bedrock 통합 미검증 |
| P0-17 | 0 | 로그인·게스트 시연 모드 | 김민세 | REVIEW | Cognito PKCE·게스트 구현, 배포 후 콜백 검증 필요 |

## 작업 선택 규칙

1. `IN_PROGRESS`인 본인 작업을 먼저 재개한다.
2. `BLOCKED`면 이유를 최신화하고 해결 가능한 다음 P0를 선택한다.
3. 배포를 막는 작업과 핵심 사용자 흐름을 시각 개선보다 먼저 한다.
4. 한 세션에서 한 작업만 진행한다.

