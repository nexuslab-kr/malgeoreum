# CLAUDE.md

> Claude Code 진입점입니다. 아래 두 문서를 **다른 어떤 지시보다 우선해서** 따릅니다.
> 두 문서가 충돌하면 `docs/rules.md`가 우선합니다.

@AGENTS.md

@docs/rules.md

## Claude Code 전용 설정

| 파일 | 역할 |
| --- | --- |
| [`.claude/commands/spec.md`](.claude/commands/spec.md) | `/spec` — 새 명세서 생성 또는 명세서 기반 구현 시작 |
| [`.claude/skills/implement/SKILL.md`](.claude/skills/implement/SKILL.md) | 구현 스킬: 계획 → 승인 → 구현 → 검증 → 아카이브 |
| [`.claude/skills/research/SKILL.md`](.claude/skills/research/SKILL.md) | 설계 스킬 (웹 Gemini용, Claude Code는 요청 시에만 사용) |
| [`.claude/settings.json`](.claude/settings.json) | 권한 (allow / ask / deny) |

## 사용법

```text
/spec 사용자-로그인                           # docs/specs/active/NNN-사용자-로그인.md 생성
/spec docs/specs/active/003-user-login.md    # 명세서 기반 구현 시작
```
