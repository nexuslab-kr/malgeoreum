# CLAUDE.md

> Claude Code용 진입점 파일입니다. 실제 규칙과 작업 절차는 도구에 종속되지 않는 공통 문서로 분리되어 있습니다.
> 프로젝트 메타데이터(Service Name, Goal, Tech Stack, Key Commands)는 [`docs/rules.md`](docs/rules.md)에서 채우고 관리합니다.

## 반드시 따를 공통 규칙

아래 문서는 Claude Code가 이 파일을 읽을 때 함께 불러옵니다. (언어, Git & Branch 전략, 안전 수칙 포함)

@docs/rules.md

## 스킬 매뉴얼

| 상황 | 매뉴얼 | Claude Code에서 실행 |
| --- | --- | --- |
| 명세서 기반 구현 (계획 → 승인 → 구현 → 기록) | [`skills/implement.md`](skills/implement.md) | `/spec docs/specs/NNN-기능명.md` |
| 리서치 · 브레인스토밍 · 명세서 초안 | [`skills/research.md`](skills/research.md) | "`skills/research.md`에 따라 진행해 줘" |

## Claude Code 전용 설정

- 권한(allow / ask / deny): [`.claude/settings.json`](.claude/settings.json)
- 슬래시 명령어: [`.claude/commands/spec.md`](.claude/commands/spec.md) → `skills/implement.md`를 실행하는 래퍼
