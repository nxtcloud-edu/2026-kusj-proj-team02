---
name: dondream-frontend
description: "DES-05 승인 후 돈드림의 랜딩, 조건 입력, Cognito·게스트 UI, 추천 결과, 정렬·필터, 상세·근거와 AI 설명 화면을 React·TypeScript·Vite로 구현·리팩터링·검토할 때 사용한다. 반응형·상태·브라우저 시각 검증을 포함한다."
---

# 돈드림 프론트엔드

대화 UI는 /api/chat의 question/confirm/results/message/fallback을 소비한다. 모델 조건 제안은 확인 카드 이후에만 적용한다. 최신 승인 설계(CHAT-04)는 서버가 검증한 question.suggestedReplies를 입력창 위 가로 스크롤 배지로 렌더링한다. 선택은 초안만 채우고 수정/전송 후 확인한다. 별도 선택형 모드와 프론트 고정 선택지는 만들지 않는다. 예시 생성 실패는 직접 입력을 유지하며 해석 실패와 구분한다. 기본 정보 이후 질문 순서를 화면 코드에 고정하지 않는다.

승인된 설계를 현재 스택에 가장 작고 검증 가능한 변경으로 구현한다.

## 시작 조건

1. `docs/TASKS.md`에서 담당자, 선행 작업과 DES-05 상태를 확인한다.
2. 먼저 저장소의 `docs/design/README.md`(로컬 디자인 구현 팩)의 PNG·가이드와 화면 명세·API 계약을 읽는다. 이 자료로 구현할 때 Figma 연결은 필수가 아니다. 새 디자인 변경이나 팩 갱신이 필요할 때만 Figma 원본을 확인한다.
3. 영향받는 route, React 컴포넌트, 상태·타입 계약, CSS 변수, 테스트와 build 명령을 확인한다.
4. DES-05가 끝나지 않았다면 최종 스타일 구현 대신 계약·기술 준비만 한다.

## 구현 원칙

- React 19·TypeScript·Vite 다중 진입점과 현재 CSS 방식을 유지한다. 다른 프레임워크, Tailwind, UI 라이브러리를 자동 도입하지 않는다.
- 김도영·김누리한의 담당 경로와 `apps/web/src/pages/assessment/AppPage.tsx` 통합 경계를 지킨다.
- 화면은 함수 컴포넌트로 분리하고 사용자 상호작용 상태는 React가 소유하게 한다. 서버 응답·규칙 계약에는 명시적 TypeScript 타입을 둔다.
- 파생 값은 렌더 중 계산하고, 외부 시스템 동기화가 아닌 상태 파생을 위해 Effect를 추가하지 않는다.
- `/`와 `/app/` 진입 HTML은 React root와 배포 설정만 두고 실제 화면 마크업을 중복하지 않는다.
- 실제 돈드림 콘텐츠를 사용하고 존재하지 않는 기능·혜택·수치를 만들지 않는다.
- 디자인 토큰을 CSS custom properties로 한 곳에서 관리하고 임의 hex·spacing을 반복하지 않는다.
- 모바일 우선으로 구현하되 390px, 768px, 1440px에서 정보 우선순위를 보존한다.
- 기본·hover·focus·active·disabled·loading·empty·error·unknown·closed 상태를 구현한다.
- 정렬·필터는 현재 선택, 결과 건수, 전체 초기화와 URL/상태 보존 계약을 따른다.
- animation은 의미가 있을 때만 사용하고 reduced motion 대안을 둔다.
- `dondream-accessible-ui` 기준을 동시에 적용한다.

## 시각 검증

1. `npm run verify`를 실행한다.
2. `/`와 `/app/`을 실제 브라우저에서 연다.
3. 변경한 상태를 390px, 768px, 1440px로 캡처하거나 직접 확인한다.
4. 겹침, 잘림, 예상치 못한 줄바꿈, focus, hover, 오류·빈 상태를 확인한다.
5. Figma가 있으면 동일 프레임 스크린샷과 비교하고 차이를 수정한다.

렌더링하지 않고 소스만 보고 시각 검증을 통과했다고 말하지 않는다. 브라우저를 사용할 수 없으면 코드·테스트 통과와 시각 미검증을 구분해 보고한다.
