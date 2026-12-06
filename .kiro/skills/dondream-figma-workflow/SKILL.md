---
name: dondream-figma-workflow
description: "돈드림 화면을 Figma에서 생성·수정하거나 승인된 Figma 프레임을 정적 HTML·CSS·ES Modules 코드로 구현할 때 사용한다. Figma URL·node ID·디자인 토큰·컴포넌트 라이브러리·디자인 대 코드 비교 작업에 적용한다."
---

# 돈드림 Figma 왕복 작업

Figma는 화면 승인과 구현 검증의 기준이며, 저장소의 동작·접근성·기술 제약을 대체하지 않는다.

## 연결 확인

1. 사용 가능한 Figma 도구와 대상 파일·프레임을 확인한다.
2. 쓰기 작업 전 대상 file key, node ID, 변경 범위를 명시한다.
3. Figma 연결이 없으면 `docs/SCREEN_DESIGN_BRIEF.md`에 구현 가능한 명세를 작성하고 Figma 작업을 완료했다고 주장하지 않는다.

## 화면을 Figma에 만들 때

1. `dondream-product-design`의 승인된 흐름과 토큰부터 읽는다.
2. primitive를 반복해 그리지 말고 토큰, auto-layout, 재사용 컴포넌트와 variant를 사용한다.
3. 버튼·입력·선택·chip·카드·모달의 default, hover, focus, active, disabled, loading, error 상태를 만든다.
4. 390px, 768px, 1440px 프레임을 같은 정보 구조로 구성한다.
5. 실제 한국어 문구와 실제 혜택 예시를 사용한다. lorem ipsum이나 영문 브랜드명을 넣지 않는다.
6. 화면별 목적, 주요 CTA, 예외 상태와 토큰 사용을 확인하고 DES 승인 기록에 링크한다.

## 승인된 Figma를 코드로 옮길 때

1. 정확한 frame/node의 디자인 컨텍스트와 스크린샷을 함께 가져온다.
2. 레이아웃, 타입, 색, spacing, asset, variant와 반응형 제약을 추출한다.
3. 생성된 React·Tailwind 표현을 최종 코드로 복사하지 않는다. 이 저장소의 정적 HTML·CSS·ES Modules 구조와 기존 파일 책임에 맞춘다.
4. 기존 컴포넌트와 CSS 변수를 우선 재사용하고 새 의존성이나 프레임워크를 추가하지 않는다.
5. DOM 의미 구조, 키보드 동작과 API 상태 처리를 보존한다.
6. 실제 브라우저를 390px, 768px, 1440px로 렌더링해 Figma 스크린샷과 비교한다.

## 중단 조건

- DES-05 승인 없음
- 대상 프레임·variant 불명확
- 필요한 asset의 사용 권리 불명확
- Figma와 API 계약이 충돌
- 시각 일치를 위해 접근성이나 핵심 동작을 깨야 함

중단 시 임의로 보완하지 말고 충돌과 선택지를 김민세에게 보고한다.
