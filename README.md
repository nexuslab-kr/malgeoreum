# ai-workflow-templates

특정 AI 도구에 종속되지 않는 **Spec-Driven AI 개발**용 GitHub 템플릿 레포지토리입니다.
규칙(`docs/rules.md`)과 스킬 매뉴얼(`skills/`)을 공통 문서로 두고, Gemini CLI·Claude Code 같은 각 도구는 얇은 진입점 파일로 이 문서를 참조합니다.

## 구성

### 공통 (도구 독립)

| 파일 | 역할 |
| --- | --- |
| [`docs/rules.md`](docs/rules.md) | 프로젝트 공통 규칙: 메타데이터, 언어, Git & Branch, 안전 수칙 |
| [`skills/research.md`](skills/research.md) | 스킬: 리서치 · 브레인스토밍 · 명세서 초안 작성 |
| [`skills/implement.md`](skills/implement.md) | 스킬: 명세서 기반 계획 → 승인 → 구현 → 기록 |
| [`docs/specs/000-template.md`](docs/specs/000-template.md) | 기능 구현 명세서 표준 양식 (7개 섹션) |
| [`.gitignore`](.gitignore) | 민감 정보, 의존성, IDE 임시 파일 제외 |

### 도구별 진입점

| 파일 | 역할 |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | 범용 진입점: Codex, Cursor 등 `AGENTS.md`를 읽는 도구용 (규칙·스킬 안내) |
| [`CLAUDE.md`](CLAUDE.md) | Claude Code 진입점: `docs/rules.md` 불러오기, 스킬 안내 |
| [`.claude/commands/spec.md`](.claude/commands/spec.md) | `/spec` 슬래시 명령어: `skills/implement.md` 실행 래퍼 |
| [`.claude/settings.json`](.claude/settings.json) | Claude Code 권한 (allow / ask / deny) |
| [`.gemini/GEMINI.md`](.gemini/GEMINI.md) | Gemini CLI 진입점: `docs/rules.md` + `skills/research.md` 불러오기 |

> `AGENTS.md`를 읽지 않는 다른 AI 도구를 쓸 때는 그 도구의 지침 파일에서 `docs/rules.md`와 필요한 `skills/*.md`를 읽도록 안내하면 됩니다.

## 워크플로우

```text
[리서치 담당 에이전트] skills/research.md → docs/specs/NNN-기능명.md 작성
        ↓   (예: Gemini CLI)
[구현 담당 에이전트] skills/implement.md → 계획 승인 → feat/NNN-기능명 브랜치에서 구현
        ↓   (예: Claude Code `/spec docs/specs/NNN-기능명.md`)
작업 브랜치 → dev (Squash and Merge) → main (일반 Merge)
```

---

## 🚀 새 프로젝트 시작 가이드

GitHub에서 **`Use this template` → `Create a new repository`** 로 새 레포를 만든 뒤 아래 4단계를 진행하세요.

### ✅ Step 1. 클론 및 `dev` 브랜치 생성

```bash
git clone https://github.com/<계정>/<새-레포>.git
cd <새-레포>
git checkout -b dev
git push -u origin dev
```

- [ ] 로컬 클론 완료
- [ ] `dev` 브랜치 생성 및 push 완료

### ✅ Step 2. `docs/rules.md` 프로젝트 메타데이터 채우기

- [ ] **Service Name**, **Goal**, **Tech Stack** 작성
- [ ] **Key Commands** (Build / Test / Lint) 작성
- [ ] 기술 스택에 맞게 `.claude/settings.json`의 `allow` 명령어 조정 (예: `pnpm`, `uv`, `go test`)
- [ ] 필요하면 `.gitignore`에 스택별 항목 추가

### ✅ Step 3. GitHub 저장소 설정

- [ ] **Settings → General → Default branch**를 `dev`로 변경 (PR 기본 대상)
- [ ] **Settings → General → Pull Requests**에서 `Allow squash merging`, `Allow merge commits` 활성화
- [ ] **Settings → Branches**에서 `main`, `dev` 보호 규칙 추가 (직접 push 및 force push 금지)
- [ ] `.env.example`에 필요한 환경 변수 **키 이름만** 기록 (실제 값은 절대 커밋 금지)

### ✅ Step 4. 첫 명세서 작성 및 구현 시작

1. 리서치 담당 에이전트(예: Gemini CLI)가 `skills/research.md`에 따라 기획·리서치를 진행하고 `docs/architecture.md`를 작성합니다.
2. `docs/specs/000-template.md`를 복사해서 첫 명세서를 만듭니다.

   ```bash
   cp docs/specs/000-template.md docs/specs/001-기능명.md
   ```

3. 구현 담당 에이전트에게 `skills/implement.md`에 따라 구현을 맡깁니다.

   ```text
   # Claude Code
   /spec docs/specs/001-기능명.md

   # 그 밖의 도구
   skills/implement.md에 따라 docs/specs/001-기능명.md를 구현해 줘
   ```

- [ ] `docs/architecture.md` 작성
- [ ] `docs/specs/001-기능명.md` 작성 및 확정
- [ ] 구현 스킬 실행 → 계획 승인 → `feat/001-기능명` 브랜치에서 구현
- [ ] PR 생성 후 `dev`로 **Squash and Merge**

---

## 핵심 규칙 요약

- 커밋 메시지, 코드 주석, 브리핑은 **한국어**로 작성
- 브랜치 접두사: `feat/`, `fix/`, `refactor/`, `docs/`, `chore/` (**`feature/` 사용 금지**)
- 커밋 형식: `타입: 한 줄 요약` (마침표 생략)
- `.env`, API 키 하드코딩 및 커밋 **절대 금지**
