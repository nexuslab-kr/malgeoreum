# [004] 백엔드 · DB · API 문서와 GitHub 협업 템플릿

> - **작성일:** 2026-12-01
> - **작성자:** JohnblStar
> - **브랜치:** `docs/004-backend-docs-and-templates`
> - **상태:** 완료
> - **위치:** 작성 · 구현 중에는 `docs/specs/active/`, 완료 후 `docs/specs/archive/`

---

## 1. 목표 (Goal)

- 002(백엔드)와 003(DB)의 결과를 설명하는 Living Docs를 만든다.
- 팀 협업용 PR · 이슈 템플릿과 저장소 단위 커밋 · PR 서명 설정을 추가한다.

## 2. 범위 (In / Out of Scope)

### In Scope (구현 대상)

- `docs/architecture.md`, `docs/database.md`, `docs/api-spec.md`
- `docs/rules.md`의 `Key Commands` (백엔드 명령만)
- `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/`
- `.claude/settings.json`의 `attribution`

### Out of Scope (수정 금지 · 제외 대상)

- `backend/`, `supabase/`, `frontend/`, `prototype/`, `README.md`
- `docs/rules.md`의 `Key Commands` 외 부분

## 3. 기술 및 데이터 스펙 + 핵심 예외 처리

### API

새로 구현하는 API 없음. 계약은 [`api-spec.md`](../../api-spec.md)에 있다.

### DB 구조

변경 없음. 설명은 [`database.md`](../../database.md)에 있다.

### 데이터 형식

```json
{ "attribution": { "commit": "", "pr": "" } }
```

### 핵심 예외 처리

| # | 예외 상황 | 대응 방법 |
| --- | --- | --- |
| 1 | 문서가 아직 병합되지 않은 002 · 003의 파일을 링크함 | 002, 003을 먼저 병합 |
| 2 | 구현과 계획이 섞여 읽힘 | 구현 상태를 구분해 표기 |

## 4. 인프라 및 환경 설정 변경

| 항목 | 내용 |
| --- | --- |
| 추가할 `.env` 키 | 없음 |
| 신규 패키지 | 없음 |
| Docker / 포트 변경 | 없음 |

## 5. 단계별 작업 목록 (Tasks)

- [x] Step 1: 커밋 · PR 서명 설정
- [x] Step 2: 아키텍처 · DB · API 문서
- [x] Step 3: `rules.md` Key Commands
- [x] Step 4: PR · 이슈 템플릿
- [x] Step 5: 검증

## 6. 검증 기준 (Verification)

### 실행할 명령어

```bash
git diff origin/dev -- docs/rules.md .claude/settings.json
# 링크 대상, JSON 문법, DB 컬럼 대조는 저장소 밖의 임시 스크립트로 확인
```

### 정상 동작 판정 기준

- [x] Markdown 상대 링크의 대상이 `dev` + 002 + 003 + 004를 합친 파일 목록에 있다
- [x] `database.md`의 테이블 · 컬럼 · 인덱스 · 정책 이름이 마이그레이션 적용 결과와 일치한다
- [x] `api-spec.md`의 JSON 예시가 파싱되고, 구현 API의 요청 예시가 002 스키마를 통과한다
- [x] `.claude/settings.json`이 유효한 JSON이고 기존 `allow` · `ask` · `deny`가 그대로다
- [x] `rules.md`는 Key Commands 블록만 바뀌었다

## 7. 구현 메모 (Implementation Notes)

- 삼진아웃 기준(변경 요청 1회 = 1아웃, 3아웃이면 PR을 닫고 재설계)은 정해진 규칙이 없어 템플릿에 초안으로 넣었다. 팀 확인이 필요하다.
- GitHub 템플릿은 기본 브랜치(`main`)에 반영된 뒤에 적용된다. `review` 라벨은 저장소에 만들어야 붙는다.
- `rules.md` 1장, 2장 스택 표, 3장 가드레일은 비어 있는 상태 그대로다.
