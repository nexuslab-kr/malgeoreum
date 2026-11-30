# AI 협업 워크플로우 안내

넥서스랩(NexusLab) 표준 **웹 Gemini + 로컬 Claude Code 2체제** 개발 템플릿(`ai-workflow-templates`) 안내입니다.
웹 Gemini가 설계와 명세서를 맡고, 로컬 Claude Code가 그 명세서를 기준으로 구현·테스트·문서 동기화를 맡습니다.

## 폴더 구조

> 아래는 템플릿 기본 구조입니다. 이 프로젝트의 현재 구조는 [`README.md`](../README.md)를 참고하세요.

```text
.
├── AGENTS.md                      # 부트스트랩: 2체제 역할 분담, 참조 규칙
├── CLAUDE.md                      # Claude Code 진입점: AGENTS.md + docs/rules.md 불러오기
├── .claude/
│   ├── settings.json              # Claude Code 권한 (파괴적 명령어 · 민감 파일 차단)
│   ├── commands/
│   │   └── spec.md                # /spec: 명세서 생성 또는 구현 시작
│   └── skills/
│       ├── implement/SKILL.md     # Claude Code 구현 스킬
│       └── research/SKILL.md      # 웹 Gemini 설계 지침
├── docs/
│   ├── rules.md                   # 최우선 규칙: 기술 스택, 도메인·보안 가드레일, Git, 안전장치
│   └── specs/
│       ├── _template.md           # 명세서 표준 양식
│       ├── active/                # 작성 · 구현 중인 명세서
│       └── archive/               # 구현 · 검증이 끝난 명세서
└── .gitignore
```

| 파일 | 누가 읽나 | 역할 |
| --- | --- | --- |
| [`AGENTS.md`](../AGENTS.md) | 웹 Gemini, Claude Code | 역할 분담과 작업 흐름 |
| [`docs/rules.md`](rules.md) | 웹 Gemini, Claude Code | 프로젝트 규칙 (1~3장은 프로젝트별로 채움) |
| [`.claude/skills/research/SKILL.md`](../.claude/skills/research/SKILL.md) | 웹 Gemini | 설계 · 리서치 · 명세서 작성 절차 |
| [`.claude/skills/implement/SKILL.md`](../.claude/skills/implement/SKILL.md) | Claude Code | 계획 → 승인 → 구현 → 검증 → 아카이브 절차 |
| [`docs/specs/_template.md`](specs/_template.md) | 웹 Gemini, Claude Code | 명세서 7개 섹션 양식 |

## 워크플로우

```text
① 웹 Gemini   설계 · 리서치 → 명세서 본문 작성
② Claude Code /spec <작업명>                     → docs/specs/active/NNN-작업명.md 생성, 본문 반영
③ Claude Code /spec docs/specs/active/NNN-작업명.md
              → 계획 브리핑 → 승인 → feat/NNN-작업명 브랜치에서 구현 → 검증
              → Living Docs 갱신 → 명세서를 docs/specs/archive/ 로 이동
④ PR          feat/NNN-작업명 → dev (Squash Merge) → main (일반 Merge)
```

---

## 🚀 새 프로젝트 초기 세팅

GitHub에서 **`Use this template` → `Create a new repository`** 로 새 레포를 만들고 클론합니다.

```bash
git clone https://github.com/<계정>/<새-레포>.git
cd <새-레포>
```

### Step 1. 프로젝트별 규칙 채우기

[`docs/rules.md`](rules.md)의 플레이스홀더(`<!-- -->`)를 채웁니다. 4장 이후의 공통 원칙은 바꾸지 않습니다.

- [ ] **1장 프로젝트 개요:** Service Name, Goal
- [ ] **2장 [기술 스택]:** 스택 표, Key Commands (Install / Dev / Build / Test / Lint)
- [ ] **3장 [프로젝트 특화 도메인 및 보안 가드레일]:** 도메인 규칙, 보안 가드레일, 수정 금지 영역
- [ ] 스택에 맞게 [`.claude/settings.json`](../.claude/settings.json)의 `allow` 명령어 조정 (예: `pnpm`, `uv`, `go test`)
- [ ] 필요하면 `.gitignore`에 스택별 항목 추가
- [ ] 필요한 환경 변수의 **키 이름만** `.env.example`에 기록 (실제 값은 절대 커밋 금지)

```bash
git add .
git commit -m "docs: 프로젝트 규칙 초기 설정"
git push origin main
```

### Step 2. `dev` 브랜치 생성 및 저장소 설정

```bash
git checkout -b dev
git push -u origin dev
```

- [ ] **Settings → General → Default branch**를 `dev`로 변경 (PR 기본 대상)
- [ ] **Settings → General → Pull Requests**에서 `Allow squash merging`, `Allow merge commits` 활성화
- [ ] **Settings → Branches**에서 `main`, `dev` 보호 규칙 추가 (직접 push 및 force push 금지)

### Step 3. 웹 Gemini 준비 및 첫 스펙 작성

1. 웹 Gemini에서 이 프로젝트용 Gem(또는 대화)을 만들고 아래 4개 파일을 업로드합니다.
   - `AGENTS.md`
   - `docs/rules.md`
   - `.claude/skills/research/SKILL.md`
   - `docs/specs/_template.md`
2. 웹 Gemini에게 첫 기능을 설계하고 명세서를 작성하게 합니다. 첫 번호는 `001`입니다.
3. 로컬 Claude Code에서 명세서 파일을 만들고 Gemini가 쓴 본문을 반영합니다.

   ```text
   /spec user-login
   ```

4. 명세서를 확정한 뒤 구현을 시작합니다.

   ```text
   /spec docs/specs/active/001-user-login.md
   ```

- [ ] `docs/specs/active/001-작업명.md` 작성 및 확정
- [ ] 계획 승인 → `feat/001-작업명` 브랜치에서 구현 → 검증
- [ ] 명세서 `archive/` 이동 및 Living Docs 갱신
- [ ] PR 생성 후 `dev`로 **Squash Merge**

> `docs/rules.md`가 바뀌면 웹 Gemini에 업로드한 파일도 새 버전으로 교체합니다.

---

## 핵심 규칙 요약

- 커밋 메시지, 코드 주석, 브리핑, 문서는 **한국어**
- 브랜치: `dev`에서 `feat/`·`fix/`·`docs/`·`refactor/`·`chore/` + `NNN-작업명` (**`feature/` 금지**)
- 커밋: `타입: 한 줄 요약` (Conventional Commits, 마침표 없음)
- 수정 전 Plan First 브리핑, 에러 자가 수정 최대 3회
- `rm -rf`, `--force`, `reset --hard` 금지 / `.env`·키 파일 접근 및 커밋 금지
