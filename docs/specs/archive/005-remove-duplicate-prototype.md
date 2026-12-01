# [005] 중복 프로토타입 폴더 삭제

> - **작성일:** 2026-12-01
> - **작성자:** JohnblStar
> - **브랜치:** `chore/005-remove-duplicate-prototype`
> - **상태:** 완료
> - **위치:** 작성 · 구현 중에는 `docs/specs/active/`, 완료 후 `docs/specs/archive/`

---

## 1. 목표 (Goal)

- `dev`에 남은 `nexus-lab-web/`을 삭제해 프로토타입을 `prototype/nexuslab/` 한 곳에만 둔다.

## 2. 범위 (In / Out of Scope)

### In Scope (구현 대상)

- `nexus-lab-web/`의 파일 4개 삭제

### Out of Scope (수정 금지 · 제외 대상)

- `prototype/`, `frontend/`, `backend/`, `supabase/`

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
| 1 | 삭제할 파일이 보존본과 다름 | 삭제 전에 4개 파일의 blob 해시를 비교 |
| 2 | 삭제한 경로를 참조하는 곳이 있음 | 저장소 전체를 검색 |

## 4. 인프라 및 환경 설정 변경

| 항목 | 내용 |
| --- | --- |
| 추가할 `.env` 키 | 없음 |
| 신규 패키지 | 없음 |
| Docker / 포트 변경 | 없음 |

## 5. 단계별 작업 목록 (Tasks)

- [x] Step 1: 파일 비교와 참조 검색
- [x] Step 2: `nexus-lab-web/` 삭제

## 6. 검증 기준 (Verification)

### 실행할 명령어

```bash
git ls-files -s prototype/nexuslab
git ls-tree -r origin/dev -- nexus-lab-web
git diff --name-status origin/dev
```

### 정상 동작 판정 기준

- [x] 삭제한 4개 파일의 blob 해시가 `prototype/nexuslab/`의 파일과 같다
- [x] `prototype/`에 변경이 없다
- [x] `nexus-lab-web/`을 참조하는 실행 코드와 안내 문서가 없다

## 7. 구현 메모 (Implementation Notes)

- 이 폴더는 [001](001-repo-restructure.md)에서 `prototype/nexuslab/`으로 옮겼으나 `dev`의 기존 업로드 커밋과 병합하면서 다시 남았다.
- 남은 참조는 001 명세서의 이동 기록뿐이며, 이력이므로 고치지 않았다.
