# [001] 저장소 디렉토리 구조 정리

> - **작성일:** 2026-11-30
> - **작성자:** JohnblStar + Claude Code
> - **브랜치:** `chore/001-repo-restructure`
> - **상태:** 완료
> - **위치:** 작성 · 구현 중에는 `docs/specs/active/`, 완료 후 `docs/specs/archive/`

---

## 1. 목표 (Goal)

- 업로드된 화면 프로토타입을 `prototype/`에 격리하고, 정식 개발용 폴더 뼈대를 만든다.
- 템플릿 README를 `docs/workflow.md`로 옮기고, 말걸음 프로젝트 README를 작성한다.

## 2. 범위 (In / Out of Scope)

### In Scope (구현 대상)

- `nexus-lab-web/` → `prototype/nexuslab/` 이동
- `README.md` → `docs/workflow.md` 이동, 새 `README.md` 작성
- `prototype/README.md`, `frontend/.gitkeep`, `supabase/.gitkeep` 추가
- `.gitignore`에 Next.js · Supabase 항목 추가

### Out of Scope (수정 금지 · 제외 대상)

- 프로토타입 파일의 내용 수정
- `frontend/` Next.js 구현 (다음 작업)
- `backend/` 생성 (기술 스택 확정 전까지 보류)
- `.claude/`, `AGENTS.md`, `CLAUDE.md`, `docs/rules.md`, `docs/specs/_template.md`

## 3. 기술 및 데이터 스펙 + 핵심 예외 처리

### API

없음

### DB 구조

없음

### 데이터 형식

없음

### 핵심 예외 처리

| # | 예외 상황 | 대응 방법 |
| --- | --- | --- |
| 1 | 파일 이동 후 프로토타입의 상대 경로가 깨짐 | 4개 파일을 같은 폴더에 함께 이동하고 실행해 확인 |
| 2 | 문서 이동 후 상대 링크가 깨짐 | `docs/` 기준으로 고치고 대상 파일 존재 확인 |

## 4. 인프라 및 환경 설정 변경

| 항목 | 내용 |
| --- | --- |
| 추가할 `.env` 키 | 없음 |
| 신규 패키지 | 없음 |
| Docker / 포트 변경 | 없음 |

## 5. 단계별 작업 목록 (Tasks)

- [x] Step 1: 프로토타입 이동
- [x] Step 2: README 이동 및 새로 작성, `prototype/README.md` 작성
- [x] Step 3: 폴더 뼈대 추가 및 `.gitignore` 갱신

## 6. 검증 기준 (Verification)

### 실행할 명령어

```bash
git diff --cached -M --stat origin/dev
# Markdown 상대 링크 대상 존재 확인
# headless 브라우저로 prototype/nexuslab/nexus-lab.html 열기
```

### 정상 동작 판정 기준

- [x] 프로토타입 4개 파일의 내용이 이동 전과 동일하다
- [x] 이동한 위치에서 로그인 화면이 표시된다
- [x] Markdown 상대 링크의 대상 파일이 모두 존재한다
- [x] Out of Scope 파일에 변경이 없다

## 7. 구현 메모 (Implementation Notes)

- 원본 소스가 없어 업로드된 빌드 결과물을 내용 변경 없이 `prototype/nexuslab/`에 보관한다. `frontend/` 구현은 다음 작업으로 분리한다.
- 검증: blob 해시 동일, Markdown 상대 링크 정상, headless Edge에서 로그인 화면 표시 확인. 로그인 이후 화면은 확인하지 않았다.
- Living Docs: `README.md`와 `docs/workflow.md`를 반영했다. `docs/rules.md`는 수정하지 않았다.
