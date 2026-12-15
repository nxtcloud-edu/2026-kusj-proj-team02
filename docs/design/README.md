# Figma 없이 구현하는 돈드림 UI 가이드

학과 맞춤 추천과 추가 확인은 [V10 화면](#v10), 관심 등록은 [V9 화면](#v9)을 참고한다.

## 해커톤 게스트 범위 · 2026-12-08 · 빠른 온보딩 반영 · 2026-12-13

**현재 구현은 게스트 전용이다.** 기존 39개 PNG와 ONB-05 전의 온보딩·런타임 캡처는 이력으로 보존한다. Figma 원본에는 ONB-05의 첫 대화 질문, 단일 조건 질문, 반응형 추천 패널을 기존 프레임에 반영했다. 모든 폭에서 `내 계정` 버튼과 account/profile/save-consent 화면은 해커톤 범위에서 제외한다.

기존 대화 흐름 캡처: [모바일 시작](images/hackathon/390-start.png), [모바일 추천](images/hackathon/390-results.png), [노트북 시작](images/hackathon/1440-start.png), [노트북 추천](images/hackathon/1440-results.png). 이 캡처는 2026-12-08 오프라인 앱 검증 자료이며 빠른 온보딩 전의 시작 상태를 보여준다. 새 진입 흐름은 아래의 Figma 온보딩 프레임과 실제 구현을 기준으로 한다. 질문 예시 배지는 서버에서 생성·검증하고 웹이 가로 스크롤로 렌더링한다. 선택하면 입력 초안만 채워진다.

ONB-05 전 런타임 캡처는 [로컬 갤러리](gallery.html#onboarding-runtime-legacy)에서 이력으로 볼 수 있다. 새 설계 화면은 [Figma 첫 질문](images/figma/onboarding-interest-390.png), [조건 질문](images/figma/condition-question-390.png), [모바일 추천 패널](images/figma/recommendation-rail-390.png)과 아래 전체 해상도 표에 있다.

### ONB-05 실제 구현 캡처 2026-12-13

로컬 API·MySQL·모델 대역으로 새 플로우를 실행하고 화면을 확인했다. 브라우저 외부 요청은 차단했고 AWS 호출은 없다. 실제 Gemini는 별도 로컬 API 요청으로 관심 예시와 조건 예시 생성만 확인했다.

| 실제 구현 상태 | 모바일 | 태블릿 | 데스크톱 |
|---|---|---|---|
| 기본 정보 | [390px](images/hackathon/onb05-basic-390.png) | [768px](images/hackathon/onb05-basic-768.png) | [1440px](images/hackathon/onb05-basic-1440.png) |
| 관심 분야 질문 | [390px](images/hackathon/onb05-interest-390.png) | 입력/전체 탐색으로 질문 생략 | 직접 입력으로 질문 응답 |
| 단일 조건 질문 | [390px](images/hackathon/onb05-condition-390.png) | [768px](images/hackathon/onb05-condition-768.png) | [1440px](images/hackathon/onb05-condition-1440.png) |
| 추천 결과 패널 | [390px 하단 시트](images/hackathon/onb05-results-390.png) | [768px 패널](images/hackathon/onb05-results-768.png) | [1440px 레일](images/hackathon/onb05-results-1440.png) |

유지: 대화 입력·조건 확인·예시 답변 배지 설계·후속 질문·수정·결과·필터·상세·공식 신청 링크. 변경: 계정/인증 만료/저장 동의/회원 상태 없음, 게스트 미저장 안내와 새 대화만 제공. MySQL 전환과 배포 서비스 이름은 사용자 화면에 노출하지 않는다.


이 폴더를 읽으면 Figma 계정·플러그인 없이 구현할 수 있다. 기존 PNG 참조, ONB-05 화면 9개, 전체 75프레임 목록, 상호작용·반응형·구현 경계를 보관한다. 이미지 재현을 위해 Figma를 다시 호출할 필요는 없다.

**읽는 순서:** 이 문서 → [로컬 이미지 갤러리](gallery.html) → [화면 명세](../SCREEN_DESIGN_BRIEF.md) → [API 계약](../API.md) → 기존 코드. 갤러리는 파일을 직접 열어도 작동하며 외부 스크립트·폰트·서버가 필요 없다. 에이전트는 아래 PNG 경로를 이미지 뷰어로 열면 된다.

**우선순위:** 최신 사용자 승인·API 계약 → 화면 명세와 이 가이드 → 이미지의 시각 배치 → Figma의 고정 시연 값. 스크린샷 속 숫자·공고·날짜·예시 배지를 실제 데이터로 하드코딩하지 않는다. 이 이미지들은 구현 참고 자료이며 서비스 UI를 통째로 이미지로 표시하는 자산이 아니다.

## 핵심 이미지

| 내용 | 모바일 | 태블릿 | 데스크톱 |
|---|---|---|---|
| 기본 정보 온보딩 | [390px](images/390/onboarding-basic.png) | [768px](images/768/onboarding-basic.png) | [1440px](images/1440/onboarding-basic.png) |
| 첫 관심 질문 | [390px](images/figma/onboarding-interest-390.png) | [768px](images/figma/onboarding-interest-768.png) | [1440px](images/figma/onboarding-interest-1440.png) |
| 후보 기반 조건 질문 | [390px](images/figma/condition-question-390.png) | [768px](images/figma/condition-question-768.png) | [1440px](images/figma/condition-question-1440.png) |
| 대화와 추천 패널 | [390px](images/figma/recommendation-rail-390.png) | [768px](images/figma/recommendation-rail-768.png) | [1440px](images/figma/recommendation-rail-1440.png) |
| 질문·예시 선택 | [390px](images/390/question-examples.png) | [768px](images/768/question-examples.png) | [1440px](images/1440/question-examples.png) |
| 긴 가로 배지 목록 | [390px](images/390/region-question.png) | [768px](images/768/region-question.png) | [1440px](images/1440/region-question.png) |
| 조건 확인 | [390px](images/390/confirm.png) | [768px](images/768/confirm.png) | [1440px](images/1440/confirm.png) |
| 대화 시작 | [390px](images/390/start.png) | [768px](images/768/start.png) | [1440px](images/1440/start.png) |
| 응답별 필터 | [390px](images/390/filter-first.png) | [768px](images/768/filter-first.png) | [1440px](images/1440/filter-first.png) |
| 혜택 상세 | [390px](images/390/detail-transport.png) | [768px](images/768/detail-transport.png) | [1440px](images/1440/detail-transport.png) |

![기본 정보 온보딩](images/390/onboarding-basic.png)

### 첫 정보 화면

- 첫 화면에는 필수 학적·국적·생년월일과 고정된 고려대학교 세종캠퍼스를 표시한다. 대학 선택은 제공하지 않는다. 학과(API 검색)·학년·입학 연도·관심 혜택은 ‘추천 문맥 더하기 (선택)’에서 입력하며, 펼치지 않아도 진행된다. 서울·세종 지역 범위는 사용자가 질문에 적은 도시를 기준으로 API가 결정한다. 정확한 학번은 받지 않는다.
- 필수 항목을 빠뜨리면 한 번에 모두 알려주고 첫 누락 항목에 포커스를 옮긴다. 개별 항목에도 오류를 붙여 다시 찾아 입력할 수 있다.
- 생년월일은 브라우저 메모리에서 나이로만 계산한다. API 요청·로그·브라우저 저장소에는 생년월일을 넣지 않는다.
- 학과 검색은 고정 캠퍼스 코드 `0000070`을 사용해 공공데이터포털의 공식 API 결과만 보여준다. API 키가 없거나 검색에 실패해도 입력은 활성 상태이며 오류를 안내한 뒤 학과 없이 진행한다. 이름을 직접 입력해 공식 선택값처럼 보내지 않는다.
- 기본 정보 한 화면 뒤에는 같은 대화에서 관심 분야가 비어 있으면 먼저 묻고, 후보에 필요한 조건을 하나씩 확인한다. 별도의 추가 조건 폼은 만들지 않는다. 비어 둔 학년·입학 연도는 문맥에서 생략한다.
- 모델은 온보딩 값을 적용하거나 혜택 자격을 판정하지 않는다. 고정 대학·선택 학과·학년·입학연도는 검색 문맥이고 자격은 규칙 엔진이 결정한다.
- DB/오프라인 초기 카탈로그는 전국 혜택 4건이다. 서울·세종 지역 혜택은 공식 원문과 자격 규칙을 확인한 데이터가 등록된 뒤에만 결과에 나타난다.
- 입력은 탭 메모리에만 둔다. 새 대화나 탭 종료 시 지우며 계정·프로필 저장·서버 대화 기록을 만들지 않는다.

![첫 대화 관심 질문](images/figma/onboarding-interest-390.png)

데스크톱은 추천 레일을 고정하고 대화를 이어간다. 태블릿은 추천 패널을 접고 펼치며, 모바일은 `맞춤 혜택 N개` 버튼에서 하단 시트를 연다. 질문 중에는 진행 상태만 보여주고, 추천 완료 뒤 지원 가능·확인 필요 목록과 공식 경로를 보여준다. 지원 어려움은 사유가 있는 접힌 목록으로 둔다. 75개 전체 화면의 ID와 폭은 [manifest.json](manifest.json)에 있다.

## 하나의 화면과 상태

서비스의 실제 경로는 소개 `/`와 `/app/`이다. 온보딩은 `/app/` 기본 정보 한 화면 뒤 대화 상태로 이어진다. 조건마다 별도 화면을 만들지 않는다. 프레임 75개를 라우트 75개로 구현하지 않는다. 질문·확인·결과·오류는 같은 대화 안의 상태이며 추천 패널은 결과가 준비된 뒤 대화 옆에 유지한다.

```text
기본 정보 온보딩
  → 인사·관심 query 확인(이미 입력했으면 생략)
  → 전체 활성 혜택과 기본 프로필 비교
  → 후보에 필요한 조건 하나 질문
  → 사용자 답변/모름/현재 질문 건너뛰기
  → 서버 검증 후 후보와 다음 질문 재계산
  → 최종 추천 패널 표시, 대화 계속
  → 자유 발화로 조건 변경·후속 질문
  → 같은 모델 호출에서 자연어 응답과 제한된 동작 의도 반환
  → 응답 말풍선 + 서버가 검증한 질문/확인/추천 표시
  → 서버가 필요한 질문 선정
  → 모델이 조사 자료를 바탕으로 예시 답변 생성
  → 서버가 검증한 suggestedReplies 렌더링
  → 예시 선택 또는 직접 입력
  → 입력 초안 수정 / 전송
  → 이해한 조건 확인 / 수정
  → 다음 질문 또는 추천
  → 상세·공식 신청 링크 / 후속 질의
```

1440px는 대화와 추천 결과를 2열로 둔다. 768px는 결과 패널을 접고 펼치며, 390px는 하단 `추천 N개` 버튼에서 시트로 연다. 질문 중에는 패널에 진행 상태만 보여주고 최종 추천 카드를 먼저 표시하지 않는다. 최종 목록은 지원 가능·확인 필요를 기본으로 하고 지원 어려움은 사유와 함께 접힌 목록에서 보여준다.

### 예시 답변 배지

- 데이터는 `question.suggestedReplies: [{ label, text }]`. 모델이 공식 조사 자료·검토된 규칙·현재 질문을 근거로 생성하고 서버가 검증한다. 프론트가 질문별 문구·숫자를 임의 생성하거나 고정 배열로 대체하지 않는다.
- 하단 입력창 바로 위, ‘답변 예시 · 선택 후 수정할 수 있어요’ 안내 아래 한 줄이다. `display:flex`, `flex-wrap:nowrap`, `gap:8px`, `overflow-x:auto`; 각 배지는 `flex:0 0 auto`, `white-space:nowrap`, 최소 44px 높이다. 페이지 전체의 가로 스크롤을 만들지 않는다.
- 모바일에서 다음 배지 일부가 보일 수 있다. 이것은 가로 스크롤 단서다. 텍스트 자체를 자르거나 두 줄 목록으로 감지 없이 바꾸지 않는다. 넓은 화면에서도 같은 컨테이너를 사용한다.
- 배지 클릭은 `setDraft(reply.text)`와 입력창 초점 이동만 한다. API 호출·자동 전송·조건 적용·프로필 저장은 없다. 사용자는 문장을 고쳐서 보내거나 그대로 보낸다. 기존 초안이 있으면 선택한 예시로 교체한다.
- 보내기는 비어 있거나 처리 중이면 비활성. 전송은 기존 `action: message`다. 현재 서버 질문 하나에 대한 명확한 답은 서버가 값·원문 인용·질문 문맥을 확인한 뒤 바로 반영하고, 다른 조건 추출은 `proposal → confirm`으로 적용한다. 예시 선택 자체는 `continue`나 확인 동의로 처리하지 않는다.
- 새 질문/과거 답변 수정/새 대화 시 이전 배지의 활성 상태를 없앤다. 늦은 응답이 새 턴의 초안·배지를 덮어쓰면 안 된다. 키보드 Tab·Enter·Space로 선택하고, 입력 중 IME 조합 Enter는 전송하지 않는다.
- 모델 예시 생성 실패 또는 근거 부족이면 빈 배열로 정상 질문을 표시하고 배지 행을 숨긴다. 직접 입력은 유지한다. 이는 자연어 해석 자체의 실패와 다르다.
- 숫자 예시는 답변 형식을 보여줄 뿐 사용자의 실제 값·평균이라고 추정하지 않는다. 모름 예시는 서버 `canSkip`에 따른다. 계약의 개수·길이·범위·근거 검증은 API.md를 따른다.

### 조건 확인과 후속 요청

- [확인 카드](images/components/confirm-card.png)는 한국어 항목명과 제안된 값을 표시한다. ‘확인하고 적용’ 전에는 기존 조건을 유지한다. ‘수정하기’는 수정 가능한 초안으로 돌아간다.
- 과거 확인 버튼은 재실행할 수 없게 한다. 이미 처리한 확인 요청을 중복 제출하지 않는다.
- 결과는 판정 → 기관/분야 → 핵심 이유·마감 → 공식 경로를 읽을 수 있게 한다. `지원 가능 → 확인 필요 → 지원 어려움` 순서는 모델·점수로 뒤집지 않는다.
- 화면 필터는 그 응답의 목록에만 적용한다. 자연어 필터/조건 수정은 서버가 새 응답으로 계산한다. 과거 결과를 최신 결과처럼 덮어쓰지 않는다.
- 상세는 선택한 결과의 혜택 ID와 근거를 사용한다. 닫으면 같은 카드·필터·스크롤·초점으로 돌아간다. 마감 공고에는 신청 대신 공식 공고 확인 경로를 제공한다.
- Figma의 고정 예시는 다른 나이·모름을 선택해도 동일 결과에 도달할 수 있다. 이 연결을 판정 로직으로 옮기지 않는다. 실제 판정·질문 순서·결과는 API가 결정한다.

## 상태별 동작

| 상태 | 유지할 것 | 사용자 행동 |
|---|---|---|
| 로딩 | 현재 초안·이전 대화·결과 | 중복 보내기 방지, 처리 상태 안내 |
| 예시 생성 실패 | 정상 질문·직접 입력 | 배지 없이 직접 답변 |
| 자연어 해석 실패 | 입력한 답·이전 결과 | 같은 답변 재시도. 직접 입력 UI가 있다고 모델 장애가 해결된 것으로 취급하지 않음 |
| 자연어 응답 검증 실패 | 서버의 질문·확인·추천 결과 | 모델 문장을 숨기고 서버의 고정 안내와 검증된 결과만 표시 |
| API/DB 실패 | 조건·마지막 성공 결과 | 동일 요청 재시도 또는 명시적 오프라인 선택 |
| 추천 0건 | 정상 조회 결과·입력 조건 | 조건 수정·범위 넓히기 |
| 원문 검색 0건 | 규칙 판정·공식 안내 | 관련 문단 없음 표시; 검색 장애와 구분 |
| 원문 검색 장애 | 규칙 판정·공식 안내 | 검색을 사용할 수 없음 표시 |
| 설명 실패 | 판정·규칙 이유·공식 링크 | 기존 이유로 확인 가능 |
| 오프라인 | 예시임을 분명히 표시 | 실시간 공고·실시간 모델 생성으로 오해하지 않게 함 |
| 계정·저장 | 해커톤 제외 | 버튼·패널을 제공하지 않음 |

모든 0건·실패가 독립 스크린샷을 갖는 것은 아니다. 이 표와 SCREEN_DESIGN_BRIEF가 누락 상태의 구현 계약이다. 게스트 대화는 탭 메모리만 사용하고 서버에 저장하지 않는다. 학교·자산·관심 분야 등 현재 수집하지 않는 필드를 저장 안내에 추가하지 않는다.

## 반응형과 시각 기준

외곽은 `100dvh` 세로 flex, 헤더·입력창은 유지하고 가운데 대화만 스크롤한다. 입력창 위 배지의 높이를 포함해 본문에 `min-height:0`을 준다. 모바일 키보드·safe-area를 고려하고 마지막 메시지가 입력창 뒤에 가려지지 않게 한다. 새 메시지를 알리되 과거 내용을 읽는 사용자의 위치·포커스를 무조건 빼앗지 않는다.

| 항목 | 구현 기준 |
|---|---|
| 글꼴 | Noto Sans KR, sans-serif. 이미지에는 글꼴이 이미 렌더링됨 |
| 본문·보조 | 보조 14px/21px, 본문 16px/24px |
| 질문·결과 제목 | 18px/27px, 굵게; 확인 카드 제목 약 20px |
| 시작 제목 | 모바일 35px/52px, 넓은 화면 46px/68px |
| 주요 버튼 | 최소 높이 52px, 나머지 조작 최소 44px |
| 배지 | 최소 44px 높이, 8px 간격, 줄바꿈 없는 수평 목록 |
| 기본 간격 | 8·12·16·20·24·32px. 대화 턴 간 20~24px |
| 모서리 | 버튼 12px, 입력 테두리 14px, 사용자 말풍선 약 17px |
| 포커스 | 파란 3px outline + 3px offset; 색 외 문구 제공 |
| 작은 화면 | 600px 이하 기존 모바일 규칙. 대화/입력창 같은 좌우 여백 |
| 큰 화면 | 같은 중앙 열로 질문·배지·입력창 정렬. 전체 폭을 글줄로 채우지 않음 |
| 패널 | 기존 dialog를 재사용하고 모바일은 넓게. 닫기·Escape·초점 복귀 검수 |

색상의 현재 코드 원본은 [global.css](../../apps/web/src/styles/global.css), 배치 원본은 [conversation.css](../../apps/web/src/styles/conversation.css)다.

| 역할 | CSS 값 |
|---|---|
| 제목·브랜드 | `#102a43` |
| 주요 행동 | `#1f6ed4`, 강조 `#145dc1` |
| 정보·말풍선 배경 | `#eaf3ff` |
| 본문 | `#182230` |
| 보조 문구 | `#607086` |
| 테두리 | `#dce4ed` |
| 표면 | `#ffffff` |

**시안과 기존 코드의 차이:** 새 대표 시안은 모바일 콘텐츠 358px, 태블릿 620px, 데스크톱 680px를 쓰지만 기존 코드는 모바일 좌우 18px, 넓은 화면 최대 738px다. 이 작업은 전면 리디자인이 아니므로 기존 공통 열 규칙을 우선 재사용하고 배지·입력창을 동일 열에 맞춘다. 프레임마다 제각각의 폭을 하드코딩하지 않는다. 패널 위치도 기존 dialog 구현을 바탕으로 화면 명세의 닫기/복귀 동작을 지킨다. 새 상태에 남은 큰 빈 공간은 viewport 높이와 고정 입력창의 결과이며 고정 높이의 빈 div를 넣으라는 뜻이 아니다.

## 구현할 파일과 현재 완료 범위

| 책임 | 기존 파일 |
|---|---|
| 대화 턴·초안·확인·배지 | [AppPage.tsx](../../apps/web/src/pages/assessment/AppPage.tsx) |
| 결과별 필터·설명·상세 | [ConversationResults.tsx](../../apps/web/src/pages/assessment/ConversationResults.tsx) |
| 대화 상태 보조 함수 | [conversationModel.ts](../../apps/web/src/pages/assessment/conversationModel.ts) |
| API 클라이언트·타입 | [client.ts](../../apps/web/src/shared/api/client.ts), [types.ts](../../apps/web/src/domain/types.ts) |
| 공통 dialog | [Panel.tsx](../../apps/web/src/shared/ui/Panel.tsx), 계정 패널 제외 |
| 서버 질문·허용 실행 | [conversation.py](../../services/api/src/dondream_api/services/conversation.py) |
| 기존 Lambda | [services/ai-explainer](../../services/ai-explainer/) |

CHAT-01의 대화·확인·추천과 CHAT-04의 모델 생성 예시·배지 렌더링이 구현돼 있다. 기존 `.answer-options`의 고정 선택지/줄바꿈 레이아웃을 그대로 복사하지 말고 서버가 검증한 배지 흐름을 유지한다. 기존 React 19·TypeScript·Vite, API/Lambda 경계를 유지한다. 별도 에이전트 서버·상태 화면 라우터·DB 테이블은 필요 없다.

서버는 다음 질문을 결정한 후 기존 Lambda의 `suggest_answers`를 선택적으로 최대 1회 호출한다. 해석 호출과 합쳐 최대 2회가 될 수 있어 전체 요청 시간 예산을 나눠야 한다. 프론트 구현 편의를 위해 이 생성을 브라우저에서 호출하거나 모델 키를 클라이언트에 넣지 않는다. 전체 호출·근거 검증 계약은 API.md가 원본이다.

## 구현 완료 확인

1. API의 예시 응답을 바꾸면 화면 배지도 바뀐다. 컴포넌트에 질문별 문구 목록이 없다.
2. 배지 클릭 직후 네트워크 요청 0회·profile 불변. text가 입력 초안에 들어가고 수정 가능하다.
3. 수정 후 보내면 수정된 문장으로 1회 요청한다. 확인 전에는 조건이 바뀌지 않는다.
4. 예시 빈 배열·생성 실패에도 질문과 직접 입력이 남는다. 해석 실패·서버 실패는 각각 맞는 안내다.
5. 새 질문·새 대화·과거 답변 수정 뒤 오래된 배지/응답이 활성화되지 않는다.
6. 390/768/1440px에서 배지 내부만 가로 스크롤하며, 모바일 키보드에도 입력과 질문이 가려지지 않는다. 320px·200% 확대도 보완 검수한다.
7. 키보드 선택·입력 초점·IME Enter·스크린리더의 예시 목록 이름·dialog 복귀를 확인한다.
8. 기존 추천/필터/공식 URL 테스트를 유지하고 `npm run verify` 및 API 계약 테스트를 실행한다. 실제 모델 품질·p95·비용은 CHAT-02/04에서 따로 기록한다.

## 이미지 보관과 갱신

`manifest.json`은 75프레임의 ID/폭, 내보낸 45파일의 실제 치수·SHA-256·바이트 수를 기록한다. 임시 다운로드 URL은 저장하지 않았다. PNG는 저장소에 두고 외부 Figma 이미지 주소를 문서에 임베드하지 않는다.

업데이트할 때는 바뀐 화면만 같은 파일명으로 다시 내보내고 이미지 치수·해시·기준일, 이 가이드와 화면/API 명세의 차이를 함께 갱신한다. Figma 없이 승인된 구현을 진행했다면 그 사실과 변경 기준을 진행 기록에 남긴다. 오래된 이미지가 최신 API 계약을 덮어쓰지 않게 한다. 현재 팩은 PNG 자체의 저장·해시·대표 이미지 가독성을 검증했으며 클릭 가능한 Figma 프로토타입이나 런타임 테스트를 복제한 것은 아니다.

## 전체 로컬 이미지 목록

| 화면 | 크기 | 로컬 이미지 | Figma 노드 |
|---|---|---|---|
| [폐기 참조] 로그인·게스트 | 390×844 | [images/390/account.png](images/390/account.png) | `73:329` |
| [폐기 참조] 프로필 | 390×844 | [images/390/profile.png](images/390/profile.png) | `73:564` |
| API 오류 | 390×844 | [images/390/api-error.png](images/390/api-error.png) | `73:602` |
| [폐기 참조] 저장 동의·준비 중 | 390×844 | [images/390/save-consent.png](images/390/save-consent.png) | `90:632` |
| 원문 검색 장애 | 390×844 | [images/390/search-error.png](images/390/search-error.png) | `90:728` |
| 데이터 조회 장애 | 390×844 | [images/390/data-error.png](images/390/data-error.png) | `90:749` |
| 설명 실패 | 390×844 | [images/390/explanation-error.png](images/390/explanation-error.png) | `90:770` |
| 기본 정보 온보딩 | 390×844 | [images/390/onboarding-basic.png](images/390/onboarding-basic.png) | `204:205` |
| [이전 설계] 조건 일괄 입력 | 390×844 | [images/390/onboarding-conditions.png](images/390/onboarding-conditions.png) | `204:208` |
| 기본 정보 온보딩 | 768×1024 | [images/768/onboarding-basic.png](images/768/onboarding-basic.png) | `207:208` |
| [이전 설계] 조건 일괄 입력 | 768×1024 | [images/768/onboarding-conditions.png](images/768/onboarding-conditions.png) | `207:264` |
| 기본 정보 온보딩 | 1440×940 | [images/1440/onboarding-basic.png](images/1440/onboarding-basic.png) | `207:528` |
| [이전 설계] 조건 일괄 입력 | 1440×940 | [images/1440/onboarding-conditions.png](images/1440/onboarding-conditions.png) | `207:584` |
| 현재 관심 질문 | 390×844 | [images/figma/onboarding-interest-390.png](images/figma/onboarding-interest-390.png) | `204:208` |
| 현재 관심 질문 | 768×1024 | [images/figma/onboarding-interest-768.png](images/figma/onboarding-interest-768.png) | `207:264` |
| 현재 관심 질문 | 1440×940 | [images/figma/onboarding-interest-1440.png](images/figma/onboarding-interest-1440.png) | `207:584` |
| 현재 후보 조건 질문 | 390×844 | [images/figma/condition-question-390.png](images/figma/condition-question-390.png) | `174:273` |
| 현재 후보 조건 질문 | 768×1024 | [images/figma/condition-question-768.png](images/figma/condition-question-768.png) | `174:722` |
| 현재 후보 조건 질문 | 1440×940 | [images/figma/condition-question-1440.png](images/figma/condition-question-1440.png) | `174:1192` |
| 현재 추천 패널 | 390×844 | [images/figma/recommendation-rail-390.png](images/figma/recommendation-rail-390.png) | `106:45` |
| 현재 추천 패널 | 768×1024 | [images/figma/recommendation-rail-768.png](images/figma/recommendation-rail-768.png) | `107:467` |
| 현재 추천 패널 | 1440×940 | [images/figma/recommendation-rail-1440.png](images/figma/recommendation-rail-1440.png) | `107:1111` |
| 대화 시작 | 390×844 | [images/390/start.png](images/390/start.png) | `106:2` |
| 대화 시작 | 768×1024 | [images/768/start.png](images/768/start.png) | `107:424` |
| 대화 시작 | 1440×940 | [images/1440/start.png](images/1440/start.png) | `107:1068` |
| 지원구간 질문 | 390×844 | [images/390/income-question.png](images/390/income-question.png) | `106:19` |
| 누적 대화 | 390×844 | [images/390/conversation.png](images/390/conversation.png) | `106:45` |
| 첫 응답 필터 | 390×844 | [images/390/filter-first.png](images/390/filter-first.png) | `106:242` |
| 첫 응답 필터 | 768×1024 | [images/768/filter-first.png](images/768/filter-first.png) | `107:664` |
| 첫 응답 필터 | 1440×940 | [images/1440/filter-first.png](images/1440/filter-first.png) | `107:1308` |
| 후속 응답 필터 | 390×844 | [images/390/filter-followup.png](images/390/filter-followup.png) | `106:319` |
| 국가장학금 상세 | 390×844 | [images/390/detail-scholarship.png](images/390/detail-scholarship.png) | `106:396` |
| 근로장학금 상세 | 390×844 | [images/390/detail-work.png](images/390/detail-work.png) | `106:427` |
| K-패스 상세 | 390×844 | [images/390/detail-transport.png](images/390/detail-transport.png) | `106:458` |
| K-패스 상세 | 768×1024 | [images/768/detail-transport.png](images/768/detail-transport.png) | `107:880` |
| K-패스 상세 | 1440×940 | [images/1440/detail-transport.png](images/1440/detail-transport.png) | `107:1524` |
| 마감 공고 상세 | 390×844 | [images/390/detail-housing.png](images/390/detail-housing.png) | `106:489` |
| 처리 중 | 390×844 | [images/390/loading.png](images/390/loading.png) | `122:136` |
| 성적 질문 | 390×844 | [images/390/grade-question.png](images/390/grade-question.png) | `122:159` |
| 참여 지역 질문 | 390×844 | [images/390/region-question.png](images/390/region-question.png) | `122:182` |
| 참여 지역 질문 | 768×1024 | [images/768/region-question.png](images/768/region-question.png) | `122:409` |
| 참여 지역 질문 | 1440×940 | [images/1440/region-question.png](images/1440/region-question.png) | `122:657` |
| 조건 확인 | 390×844 | [images/390/confirm.png](images/390/confirm.png) | `174:140` |
| 조건 확인 | 768×1024 | [images/768/confirm.png](images/768/confirm.png) | `174:589` |
| 조건 확인 | 1440×1000 | [images/1440/confirm.png](images/1440/confirm.png) | `174:1059` |
| 자연어 해석 실패 | 390×844 | [images/390/interpretation-error.png](images/390/interpretation-error.png) | `174:235` |
| 질문·예시 배지 | 390×844 | [images/390/question-examples.png](images/390/question-examples.png) | `174:273` |
| 질문·예시 배지 | 768×1024 | [images/768/question-examples.png](images/768/question-examples.png) | `174:722` |
| 질문·예시 배지 | 1440×1000 | [images/1440/question-examples.png](images/1440/question-examples.png) | `174:1192` |
| 오프라인 안내 | 390×844 | [images/390/offline.png](images/390/offline.png) | `174:387` |
| 추천 결과 본문 | 354×906 | [images/components/result-content.png](images/components/result-content.png) | `106:52` |
| 공통 확인·안내 카드 | 358×192 | [images/components/confirm-card.png](images/components/confirm-card.png) | `173:38` |
| 공통 입력창 | 358×70 | [images/components/composer.png](images/components/composer.png) | `177:1106` |
| 토큰·컴포넌트 보드 | 1440×2384 | [images/components/tokens-components.png](images/components/tokens-components.png) | `76:73` |

## CHAT-07 · 대화형 탐색과 신청 준비 (2026-12-13)
현재 구현 참고 화면이다. 기존 Figma와 ONB-05 자료는 이전 단계 기록이다. 로컬 MySQL과 모델 대역으로 재현한 Chromium 캡처다.

[chat07-condition-390](images/hackathon/chat07-condition-390.png) · [chat07-condition-1366](images/hackathon/chat07-condition-1366.png) · [chat07-compare-1440](images/hackathon/chat07-compare-1440.png) · [chat07-detail-390](images/hackathon/chat07-detail-390.png) · [chat07-detail-768](images/hackathon/chat07-detail-768.png)

## CHAT-10 · 입력 복구와 공식 자료 조회
Chromium에서 로컬 모델 대역과 MySQL로 확인한 화면이다. 공식 자료는 복지로 중앙부처 공개 CSV를 사용했다.

[잘못된 답변 복구](images/hackathon/chat10-validation-390.png) · [제도 소개](images/hackathon/chat10-overview-1366.png) · [공식 자료](images/hackathon/chat10-official-1366.png)

## DATA-11 · 실제 정부24 공고에 대한 후속 대화
로컬 MySQL 및 모델 대역으로 확인한 [모바일](images/hackathon/chat11-public-390.png) · [노트북](images/hackathon/chat11-public-1366.png)

## KU-01 · 이전 화면 기록 (KU-02로 대체)
일정 기능 폐지 이전의 화면이다. 기존 기본 정보 입력은 선택 경로로 제공한다. 로컬 MySQL의 학교 공지와 대역 API로 촬영했다.

| 화면 | 모바일 | 노트북 |
|---|---|---|
| 첫 화면과 탐색 범위 | [390](images/hackathon/ku01-home-390.png) | [1366](images/hackathon/ku01-home-1366.png) |
| 대화와 추천 | [390](images/hackathon/ku01-school-390.png) | [1366](images/hackathon/ku01-school-1366.png) |
| 관심 등록 직후 일정 | [390](images/hackathon/ku01-timeline-390.png) | [1366](images/hackathon/ku01-timeline-1366.png) |

<a id="v6"></a>

## KU-02 · V6 학교 상담과 관심 알림
2026-12-13 학교 공지와 로컬 MySQL, 모델 대역을 이용한 Chromium 캡처다. 접수와 자격을 분리하고 1100px 미만에서는 하단 패널로 전환한다. 관심을 눌러도 현재 화면을 유지한다. 새 공고 예시는 읽지 않은 알림 수에 넣지 않는다.

| 화면 | 모바일 | 노트북 |
|---|---|---|
| 첫 화면 | [390](images/hackathon/ku02-home-390.png) | [1366](images/hackathon/ku02-home-1366.png) |
| 이공계 접수 확인 | [390](images/hackathon/ku02-school-390.png) | [1366](images/hackathon/ku02-school-1366.png) |
| 학교 공고 이력 | [390](images/hackathon/ku02-detail-390.png) | [1366](images/hackathon/ku02-detail-1366.png) |
| 관심 목록 | [390](images/hackathon/ku02-interests-390.png) | [1366](images/hackathon/ku02-interests-1366.png) |
| 알림 미리보기 | [390](images/hackathon/ku02-notifications-390.png) | [1366](images/hackathon/ku02-notifications-1366.png) |
| 동의 후 정부·지역 탐색 | [390](images/hackathon/ku02-public-390.png) | [1366](images/hackathon/ku02-public-1366.png) |

## V7 · 대화 화면

| 화면 | 모바일 390px | 노트북 1366px |
|---|---|---|
| 첫 질문과 생성 중지 | [모바일](images/hackathon/v7-pending-390.png) | [노트북](images/hackathon/v7-pending-1366.png) |
| 이공계 장학금 후속 상담 | [모바일](images/hackathon/v7-live-390.png) | [노트북](images/hackathon/v7-live-1366.png) |

대기 화면은 로컬 응답을 지연시켜 확인했다. 상담 화면은 로컬 MySQL과 실제 Gemini를 연결한 결과다. 문단 옆 번호로 공식 공고를 열고 동일한 후보가 이어지면 하단의 목록 버튼이나 오른쪽 패널에서 다시 확인한다.

## V8 · 최근 상담과 신청 절차

| 검증 장면 | 모바일 390px | 노트북 1366px |
| --- | --- | --- |
| 장학금에서 전자기기로 전환하고 신청 방법 확인 | [신청 절차](images/hackathon/v8-steps-390.png) | [신청 절차](images/hackathon/v8-steps-1366.png) |
| 교통비 상담 후 장학금 탭에서 이전 두 유형 재조회 | [이전 상담](images/hackathon/v8-resume-390.png) | [이전 상담](images/hackathon/v8-resume-1366.png) |

로컬 MySQL과 8011 테스트 대역으로 촬영했다. 고정 응답은 배치 확인용이다. 새 대화에서는 이전 주제 탭을 지운다. 지난 발화는 대화에 남고 추천 패널에는 활성 주제의 결과만 보인다.

<a id="v9"></a>

## V9 · 교환학생 상담과 관심 목록

로컬 MySQL과 테스트용 모델로 캡처했다. 문구는 실제 Gemini 응답과 다를 수 있다.

| 화면 | 모바일 | 노트북 |
| --- | --- | --- |
| 파견과 비용 지원 구분 | [390px](images/hackathon/v9-exchange-390.png) | [1366px](images/hackathon/v9-exchange-1366.png) |
| 관심 등록 후 | [390px](images/hackathon/v9-watch-390.png) | [1366px](images/hackathon/v9-watch-1366.png) |

<a id="v10"></a>

## V10 · 학과 맞춤 상담

[모바일 390px](images/hackathon/v10-personal-390.png) · [노트북 1366px](images/hackathon/v10-personal-1366.png)

로컬 MySQL과 학과 조회·대화 모델 대역으로 촬영했다. 학과 전용 다음 모집 예상과 학교 공통 대안의 위계를 확인한다. 기간이나 개인 조건이 불분명한 후보는 추가 확인을 펼쳐 조회한다.

V11부터 학과가 비어 있으면 채팅에서 직접 질문하고 입력창 위에 자동완성 후보를 표시한다. 미수집 학과의 안내는 한 번만 표시한다. [교내 장학금 모바일](images/hackathon/v10-scope-390.png) · [교내 장학금 노트북](images/hackathon/v10-scope-1366.png). 학과 조회 및 답변 대역으로 검증했다.

## V11 · 학과 자동완성과 지난 모집

- 학과 검색 중 [모바일](images/hackathon/v11-academic-390.png) · [노트북](images/hackathon/v11-academic-1366.png)
- 지난 모집 펼침 [모바일](images/hackathon/v11-department-390.png) · [노트북](images/hackathon/v11-department-1366.png)

학과 자동완성과 문장 생성은 화면 검사용 대역을 사용했고 모집 자료는 로컬 MySQL의 학교 공지다. 후보를 누르면 바로 답변을 전송한다. 마감된 공고는 지난 모집을 열어 원문 및 첨부를 확인하거나 관심에 담는다.
