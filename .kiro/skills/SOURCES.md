# Skill source provenance

검토일: 2026-12-06

돈드림 스킬은 아래 공개 스킬의 절차와 품질 기준을 프로젝트에 맞게 재작성한 것이다. 외부 실행 스크립트와 패키지는 포함하지 않았고, 원본의 자동 업데이트를 사용하지 않는다. 업데이트할 때는 고정 blob SHA와 새 버전의 차이, 라이선스, 권한 요구를 다시 검토한다.

| 적용 영역 | 원본 | 경로 | 검토한 blob SHA |
|---|---|---|---|
| Figma 화면 생성 | `openai/plugins` | `plugins/figma/skills/figma-generate-design/SKILL.md` | `9ce4e0b1ef480b477e503f791d5b25c1eabacb7a` |
| Figma 디자인 구현 | `openai/plugins` | `plugins/figma/skills/figma-design-to-code/SKILL.md` | `1e55d56ca8c170e6e238b241bf20dc1f1964f2cd` |
| 디자인 시스템 규칙 | `openai/skills` | `skills/.curated/figma-create-design-system-rules/SKILL.md` | `42cc4ce838276cb68a14bbb29c5a6f1e19b6e50d` |
| UI/UX 탐색 | `nextlevelbuilder/ui-ux-pro-max-skill` | `.claude/skills/ui-ux-pro-max/SKILL.md` | `ba697093a63f4831d08e3fa09203592125e17d9b` |
| 접근성 | `microsoft/a11y-llm-eval` | `config/skills/building-accessible-ui/SKILL.md` | `72141a6b52e9fb45f2de9452641a7777a24fbd9d` |
| 웹 UI 감사 | `vercel-labs/agent-skills` | `skills/web-design-guidelines/SKILL.md` | `6e67f6e080d104973fe89a7903464c74d980edca` |
| 프론트 설계·구현 | `PaulRBerg/agent-skills` | `skills/frontend-design/SKILL.md` | `02e966fc4db6226442fe1ed96611c864299c1514` |
| FastAPI | `fastapi/fastapi` | `fastapi/.agents/skills/fastapi/SKILL.md` | `fb506b9965f422ecb645d2d9e95dafd349406b66` |
| 화면 품질·UX 문구 | `toss/apps-in-toss-harness` | `packages/agent-plugin/shared/skills/design/SKILL.md` | `7e99b2cdb3a1f783b02afbd3fa0f57d53035979a` |
| UX 라이팅 | `toss/apps-in-toss-harness` | `packages/agent-plugin/shared/skills/ux-writing/SKILL.md` | `9233f607182e72d2647daa0166c932f606c2eaaa` |
| 테스트 우선 개발 | `obra/superpowers` | `skills/test-driven-development/SKILL.md` | `46838cc9e893c06259e3bdad0fc2425b36242f15` |
| 체계적 디버깅 | `obra/superpowers` | `skills/systematic-debugging/SKILL.md` | `62fc752aaef59a8bbed5d305f4cadc60f8ae07ed` |
| 완료 전 검증 | `obra/superpowers` | `skills/verification-before-completion/SKILL.md` | `7d45333cc4a49c57a80df6c1fe2fa777a207afbc` |
| 실행·검증·재개 워크플로 | `cursor/plugins` pstack 0.15.51 | `pstack/` 전체 643개 파일 | `ab87fbc2134ca71833bfb23e44ac4cb398960053` |

## pstack 적용 판단

README뿐 아니라 에이전트, 가이드, 60개 스킬, 22개 플레이북, Benny 자동화, PR watcher, statechart의 TypeScript·TLA+·Lean 소스와 테스트 fixture, 이미지·manifest·라이선스를 포함한 643개 파일을 고정 커밋에서 검토했다.

| 판단 | 반영 내용 | 돈드림 적용 방식 |
|---|---|---|
| 적용 | 작업 유형별 라우팅 | 조사·기능·버그·리팩터링·인프라·재개 플레이북을 `dondream-execution`에 통합 |
| 적용 | 실제 산출물로 완료 증명 | 가까운 테스트→소비자→전체 검사→실제 화면/API→라이브 경계의 증거 사다리 |
| 적용 | 검증 가능한 작은 단위 | 한 변경마다 가까운 검증 후 다음 단계 진행 |
| 적용 | 원인·전제 검증 | 최초 오류 경계 수정, 반복 실패 시 공통 전제 직접 검사 |
| 적용 | 안전한 중단·세션 재개 | 기존 팀원별 progress 파일에 완료 조건·증거·정확한 재개 지점 기록 |
| 적용 | 규칙의 구조적 강제 | `check-skills.mjs`가 필수 스킬 목록과 로컬 참조 파일을 검사 |
| 보류 | 다중 모델 panel·swarm·worktree | 현재 단독 `main` 작업 모드와 충돌하며 프로젝트 규모에 비해 운영 비용이 큼 |
| 보류 | PR watcher·자동 병합·야간 자율 실행 | 현재 PR 0개이며 merge 권한과 무인 실행 범위를 자동으로 넓히지 않음 |
| 보류 | Benny Slack 이슈 자동화 | Slack·tracker·control adapter 요구가 현재 서비스 개발 흐름에 없음 |
| 보류 | TLA+/Lean statechart 도구 | 현재 추천·CRUD·배포 범위에는 형식 검증 비용을 정당화할 동시성 불변식이 없음 |

pstack은 MIT License이며 저작권자는 Lauren Tan이다. 원문·스크립트·이미지는 복제하지 않고 원칙과 절차를 돈드림 구조에 맞게 재작성했다.

원본 라이선스와 저작권 고지는 각 저장소를 따른다. 이 저장소에는 원문이나 외부 스크립트를 복제하지 않고 돈드림 전용 절차만 기록한다.
