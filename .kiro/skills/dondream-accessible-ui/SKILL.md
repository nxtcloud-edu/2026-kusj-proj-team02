---
name: dondream-accessible-ui
description: "돈드림의 React·TypeScript UI, HTML 의미 구조, CSS, 사용자 입력, 정렬·필터, 결과 카드, 모달과 상태 메시지를 생성·수정·검토할 때 사용한다. WCAG 2.2 AA, 키보드, 스크린리더, 대비, focus와 오류 처리 검증에 적용한다."
---

# 돈드림 접근성

접근성을 시각 마감이 아니라 UI 완료 조건으로 적용한다. 범위를 줄여야 한다면 기능을 줄이고 접근성을 숨은 부채로 만들지 않는다.

## 구현 기준

- 기존의 접근 가능한 구성요소를 우선 재사용한다.
- React 컴포넌트 추상화가 native HTML 의미·label 연결·키보드 동작을 가리지 않게 한다.
- native HTML을 우선한다: `button`, `a`, `input`, `label`, `fieldset`, `legend`, `dialog`, `details`.
- 한 화면에 하나의 `main`과 논리적인 heading 순서를 사용한다.
- 반복 헤더 앞에 본문 바로가기 링크를 제공한다.
- placeholder를 label로 사용하지 않는다.
- help와 오류를 `aria-describedby` 또는 `aria-errormessage`로 입력과 연결하고 `aria-invalid`를 동기화한다.
- radio·checkbox 묶음은 `fieldset`과 `legend`를 사용한다.
- 필터의 선택·확장·결과 건수 변경을 name, role, state와 필요한 live region으로 전달한다.
- modal/drawer는 진입 focus, focus trap, Escape 닫기, 닫힌 뒤 focus 복귀를 구현한다.
- 모든 기능을 Tab, Shift+Tab, Enter, Space, Escape와 필요한 화살표 키로 사용할 수 있게 한다.
- focus outline을 제거하지 않는다. 텍스트 대비 4.5:1, 큰 글자와 주요 경계·focus는 3:1 이상을 지킨다.
- 색상만으로 상태를 전달하지 않고 아이콘이나 문구를 함께 사용한다.
- 200% 확대와 320px reflow에서 가로 스크롤·겹침·잘림을 확인한다.
- `prefers-reduced-motion`과 forced-colors를 존중한다.
- 시간 제한, 자동 진행, hover 전용 정보와 정밀 포인터 전용 동작을 만들지 않는다.

## 검증

1. 변경 화면을 키보드만으로 처음부터 끝까지 사용한다.
2. 390px·768px·1440px과 200% 확대를 확인한다.
3. 저장소에 접근성 검사기가 있으면 완전히 렌더링된 상태에서 실행한다.
4. 상태 변경, 오류, 빈 결과, modal focus를 수동 확인한다.
5. 고친 항목과 아직 수동 검증하지 못한 항목을 분리해 기록한다.

`완전히 접근 가능`이라고 주장하지 않는다. 확인한 사용자 흐름과 남은 한계를 정확히 말한다.
