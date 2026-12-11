# Figma 없이 구현하는 돈드림 UI 가이드

## 해커톤 변경 기준 · 2026-12-08

**현재 구현은 게스트 전용이다.** Figma 원본 39개 PNG는 변경 전 참조 이미지로 보존한다. 모든 폭에서 `내 계정` 버튼을 제거하고 account/profile/save-consent 화면을 구현하지 않는다. 기존 이미지에 보이는 로그인·저장 UI보다 이 지침이 우선한다. 원격 Figma 파일 자체는 이번 작업에서 수정하지 않았다.

실제 변경 후 화면: [모바일 시작](images/hackathon/390-start.png), [모바일 추천](images/hackathon/390-results.png), [노트북 시작](images/hackathon/1440-start.png), [노트북 추천](images/hackathon/1440-results.png). 이 4개는 실제 로컬 앱의 오프라인 검증 캡처이며 Figma export나 선택 AI 공급자 실동작 증거가 아니다. 질문 예시 배지는 서버에서 생성·검증하고 웹이 가로 스크롤로 렌더링한다. 선택하면 입력 초안만 채워진다.

유지: 대화 입력·조건 확인·예시 답변 배지 설계·후속 질문·수정·결과·필터·상세·공식 신청 링크. 변경: 계정/인증 만료/저장 동의/회원 상태 없음, 게스트 미저장 안내와 새 대화만 제공. MySQL 전환과 배포 서비스 이름은 사용자 화면에 노출하지 않는다.


이 폴더를 읽으면 Figma 계정·플러그인 없이 구현할 수 있다. 2026-12-08에 승인된 Figma에서 직접 내보낸 PNG 39개(약 1.5 MiB), 전체 69프레임 목록, 상호작용·반응형·구현 경계를 보관한다. 이미지 재현을 위해 Figma를 다시 호출할 필요는 없다.

**읽는 순서:** 이 문서 → [로컬 이미지 갤러리](gallery.html) → [화면 명세](../SCREEN_DESIGN_BRIEF.md) → [API 계약](../API.md) → 기존 코드. 갤러리는 파일을 직접 열어도 작동하며 외부 스크립트·폰트·서버가 필요 없다. 에이전트는 아래 PNG 경로를 이미지 뷰어로 열면 된다.

**우선순위:** 최신 사용자 승인·API 계약 → 화면 명세와 이 가이드 → 이미지의 시각 배치 → Figma의 고정 시연 값. 스크린샷 속 숫자·공고·날짜·예시 배지를 실제 데이터로 하드코딩하지 않는다. 이 이미지들은 구현 참고 자료이며 서비스 UI를 통째로 이미지로 표시하는 자산이 아니다.

## 핵심 이미지

| 내용 | 모바일 | 태블릿 | 데스크톱 |
|---|---|---|---|
| 질문·예시 선택 | [390px](images/390/question-examples.png) | [768px](images/768/question-examples.png) | [1440px](images/1440/question-examples.png) |
| 긴 가로 배지 목록 | [390px](images/390/region-question.png) | [768px](images/768/region-question.png) | [1440px](images/1440/region-question.png) |
| 조건 확인 | [390px](images/390/confirm.png) | [768px](images/768/confirm.png) | [1440px](images/1440/confirm.png) |
| 대화 시작 | [390px](images/390/start.png) | [768px](images/768/start.png) | [1440px](images/1440/start.png) |
| 응답별 필터 | [390px](images/390/filter-first.png) | [768px](images/768/filter-first.png) | [1440px](images/1440/filter-first.png) |
| 혜택 상세 | [390px](images/390/detail-transport.png) | [768px](images/768/detail-transport.png) | [1440px](images/1440/detail-transport.png) |

![질문과 예시 배지](images/390/question-examples.png)

누적 대화 이미지는 스크롤 뷰포트여서 추천 결과가 아래에 가려질 수 있다. 구현할 때 [추천 결과 본문](images/components/result-content.png)을 반드시 함께 본다. 다른 폭의 보조·오류 화면은 모바일 상태 내용과 아래 공통 반응형 규칙을 조합한다. 69개 전체 화면의 ID와 폭은 [manifest.json](manifest.json)에 있다.

## 하나의 화면과 상태

서비스의 실제 경로는 소개 `/`와 대화 `/app/`다. 프레임 69개를 라우트 69개로 구현하지 않는다. 질문·확인·결과·오류는 같은 대화 안의 상태이며 상세·필터는 기존 패널을 재사용한다. 신규 대표 상태는 질문, 공통 확인, 해석 실패, 오프라인 안내의 네 종류다. 별도 선택형 모드·설문 마법사를 만들지 않는다.

```text
자유 발화
  → 서버가 필요한 질문 선정
  → 모델이 조사 자료를 바탕으로 예시 답변 생성
  → 서버가 검증한 suggestedReplies 렌더링
  → 예시 선택 또는 직접 입력
  → 입력 초안 수정 / 전송
  → 이해한 조건 확인 / 수정
  → 다음 질문 또는 추천
  → 상세·공식 신청 링크 / 후속 질의
```

### 예시 답변 배지

- 데이터는 `question.suggestedReplies: [{ label, text }]`. 모델이 공식 조사 자료·검토된 규칙·현재 질문을 근거로 생성하고 서버가 검증한다. 프론트가 질문별 문구·숫자를 임의 생성하거나 고정 배열로 대체하지 않는다.
- 하단 입력창 바로 위, ‘답변 예시 · 선택 후 수정할 수 있어요’ 안내 아래 한 줄이다. `display:flex`, `flex-wrap:nowrap`, `gap:8px`, `overflow-x:auto`; 각 배지는 `flex:0 0 auto`, `white-space:nowrap`, 최소 44px 높이다. 페이지 전체의 가로 스크롤을 만들지 않는다.
- 모바일에서 다음 배지 일부가 보일 수 있다. 이것은 가로 스크롤 단서다. 텍스트 자체를 자르거나 두 줄 목록으로 감지 없이 바꾸지 않는다. 넓은 화면에서도 같은 컨테이너를 사용한다.
- 배지 클릭은 `setDraft(reply.text)`와 입력창 초점 이동만 한다. API 호출·자동 전송·조건 적용·프로필 저장은 없다. 사용자는 문장을 고쳐서 보내거나 그대로 보낸다. 기존 초안이 있으면 선택한 예시로 교체한다.
- 보내기는 비어 있거나 처리 중이면 비활성. 전송은 기존 `action: message`; 추출 조건은 `proposal → confirm` 이후에만 적용한다. 예시 선택을 `continue`나 확인 동의로 처리하지 않는다.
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

`manifest.json`은 69프레임의 ID/폭, 내보낸 39파일의 실제 치수·SHA-256·바이트 수를 기록한다. 임시 다운로드 URL은 저장하지 않았다. PNG는 저장소에 두고 외부 Figma 이미지 주소를 문서에 임베드하지 않는다.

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
