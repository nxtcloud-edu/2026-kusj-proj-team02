---
name: dondream-verification
description: "돈드림 기능 구현, 버그 수정, PR 검토, 배포 준비 또는 DONE 판정 전에 테스트 우선 개발, 체계적 원인 분석과 증거 기반 완료 검증이 필요할 때 사용한다. 프론트·백엔드·DB·AWS 작업 모두에 적용한다."
---

# 돈드림 검증·디버깅

기대 결과, 실제 명령과 관측 증거 없이 완료나 해결을 선언하지 않는다.

## 새 동작 또는 회귀 수정

1. acceptance criteria를 한 문장으로 적는다.
2. 동작을 증명할 가장 작은 테스트를 추가한다.
3. 테스트가 의도한 이유로 실패하는 것을 확인한다.
4. 통과에 필요한 최소 구현만 작성한다.
5. 관련 테스트와 전체 검증을 실행하고 필요할 때만 리팩터링한다.

테스트를 먼저 쓸 수 없는 UI 시각 작업은 상태별 검증 목록과 비교 스크린샷을 먼저 정의한다.

## 버그 분석

1. 재현 조건, 기대 결과, 실제 결과와 환경을 고정한다.
2. 로그·응답·데이터 흐름을 따라 최초로 잘못된 값이나 상태가 생기는 경계를 찾는다.
3. 하나의 원인 가설과 이를 반증할 최소 실험을 세운다.
4. 원인 경계에서 수정하고 같은 재현과 회귀 테스트를 다시 실행한다.

원인을 모른 채 delay, retry, catch-all exception, fallback을 추가하지 않는다. 외부 서비스 지연은 고정 sleep 대신 상태와 timeout 조건으로 다룬다.

## 완료 게이트

- 변경과 가장 가까운 테스트 통과
- `npm run verify` 통과
- `PYTHONPATH=services/api/src:services/crawler/src python -m unittest discover -s services/api/tests` 및 crawler 테스트 통과
- 인프라 변경 시 `terraform fmt -check`, `init -backend=false`, `validate` 통과
- UI 변경 시 실제 브라우저 390px·768px·1440px와 키보드 흐름 확인
- API·DB·AWS 변경 시 실패 경로와 권한 경계 확인
- `git diff --check` 통과
- 작업 기록에 명령, 결과, 남은 라이브·시각 미검증 기록

명령을 실행하지 못했거나 브라우저·AWS 자격 증명이 없으면 통과로 표시하지 않는다. 이 스킬은 worktree 생성, 서브에이전트 실행, 병합·배포 권한을 부여하지 않는다.
