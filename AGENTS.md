# AGENTS.md

> 이 저장소에서 일하는 모든 AI가 가장 먼저 읽는 부트스트랩 문서입니다.
> 모든 답변, 문서, 커밋 메시지, 코드 주석은 **한국어**로 작성합니다.

## 1. 2체제 역할 분담

| 담당 | 역할 | 산출물 |
| --- | --- | --- |
| **웹 Gemini** | 설계 · 리서치 · 명세서 작성 | `docs/specs/active/NNN-작업명.md` 초안, `docs/architecture.md` 등 설계 문서 초안 |
| **Claude Code** (로컬) | 구현 · 테스트 · 문서 동기화 | 코드, 테스트, 체크된 명세서, 갱신된 Living Docs |

- 웹 Gemini는 저장소에 직접 쓰지 않습니다. 명세서 본문을 작성해 넘기면, 사용자 또는 Claude Code가 저장소에 반영합니다.
- Claude Code는 명세서에 없는 기능을 임의로 설계하지 않습니다. 스펙이 모호하면 질문하고, 큰 설계 변경은 웹 Gemini 단계로 돌려보냅니다.

## 2. 반드시 따를 문서

1. **[`docs/rules.md`](docs/rules.md)** — 최우선 규칙: 기술 스택, 도메인·보안 가드레일, Git 컨벤션, 안전장치
2. **`docs/specs/active/`** — 현재 작업 중인 명세서. 작업 전에 해당 명세서를 끝까지 읽습니다.
3. **역할별 스킬 매뉴얼**

| 담당 | 매뉴얼 |
| --- | --- |
| 웹 Gemini | [`.claude/skills/research/SKILL.md`](.claude/skills/research/SKILL.md) |
| Claude Code | [`.claude/skills/implement/SKILL.md`](.claude/skills/implement/SKILL.md) |

## 3. 작업 흐름

```text
웹 Gemini: 설계 · 명세서 작성
    ↓  docs/specs/active/NNN-작업명.md
Claude Code: 계획 브리핑 → 승인 → 구현 → 검증 → 문서 동기화
    ↓  명세서는 docs/specs/archive/ 로 이동
feat/NNN-작업명 → dev (Squash Merge) → main (일반 Merge)
```

## 4. 핵심 규칙 요약

> 빠른 확인용입니다. 내용이 다르면 항상 `docs/rules.md`가 우선합니다.

- 수정 전 **Plan First 브리핑 → 승인** 후 작업
- 브랜치: `dev`에서 `feat/`·`fix/`·`docs/`·`refactor/`·`chore/` + `NNN-작업명` 분기 (**`feature/` 금지**)
- 커밋: 한국어 Conventional Commits (`타입: 한 줄 요약`, 마침표 없음)
- 에러 자가 수정 **최대 3회**, 초과 시 중단 후 원인 보고
- `rm -rf`, `--force`, `reset --hard` 금지 / `.env` 직접 접근·커밋 금지
