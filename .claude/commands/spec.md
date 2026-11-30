---
description: 새 명세서 생성(작업명) 또는 명세서 기반 구현 시작(명세서 경로)
argument-hint: <작업명> | docs/specs/active/NNN-작업명.md
---

# /spec — 명세서 생성 · 구현

인자: `$ARGUMENTS`

[`docs/rules.md`](../../docs/rules.md)의 모든 규칙을 지킵니다. 인자에 따라 아래 중 하나를 진행합니다.

## A. 인자가 `docs/specs/`의 기존 명세서 경로인 경우 → 구현

[`.claude/skills/implement/SKILL.md`](../skills/implement/SKILL.md)를 끝까지 읽고, 이 명세서를 입력으로 1~7단계를 **차례대로** 진행합니다.

- 명세서가 `docs/specs/archive/`에 있으면 이미 완료된 작업이므로, 진행하지 말고 사용자에게 확인합니다.

## B. 인자가 작업명(경로가 아님)인 경우 → 새 명세서 생성

1. `docs/specs/active/`와 `docs/specs/archive/`의 모든 파일에서 가장 큰 `NNN`을 찾고, 다음 번호를 3자리로 정합니다. (파일이 없으면 `001`)
2. 작업명은 영문 소문자 kebab-case로 정리합니다. (예: `사용자 로그인` → `user-login`)
3. 만들 경로 `docs/specs/active/NNN-작업명.md`를 브리핑하고 승인을 받습니다.
4. 승인 후 [`docs/specs/_template.md`](../../docs/specs/_template.md)를 그 경로로 복사하고, 제목·작성일·브랜치 필드만 채웁니다.
5. 사용자가 웹 Gemini가 작성한 명세서 본문을 함께 주었다면, 양식의 섹션에 맞춰 옮겨 적습니다. 내용을 임의로 추가하거나 바꾸지 않습니다.
6. 완료 후 `/spec docs/specs/active/NNN-작업명.md`로 구현을 시작할 수 있다고 안내합니다.

## C. 인자가 비어 있거나 경로의 파일이 없는 경우

작업을 시작하지 말고, 작업명 또는 올바른 명세서 경로를 질문합니다.
