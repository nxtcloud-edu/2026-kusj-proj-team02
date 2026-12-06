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

원본 라이선스와 저작권 고지는 각 저장소를 따른다. 이 저장소에는 원문이나 외부 스크립트를 복제하지 않고 돈드림 전용 절차만 기록한다.
