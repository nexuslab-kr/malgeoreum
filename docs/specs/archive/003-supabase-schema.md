# [003] Supabase 초기 스키마 · RLS · 기본 교구 시드

> - **작성일:** 2026-11-30
> - **작성자:** JohnblStar
> - **브랜치:** `feat/003-supabase-schema`
> - **상태:** 완료
> - **위치:** 작성 · 구현 중에는 `docs/specs/active/`, 완료 후 `docs/specs/archive/`

---

## 1. 목표 (Goal)

- 말걸음의 초기 DB 마이그레이션과 보호자 단위 접근 격리(RLS)를 준비한다.
- 기본 교구 5종 시드를 백엔드 교구 스키마와 호환되게 만든다.

## 2. 범위 (In / Out of Scope)

### In Scope (구현 대상)

- `supabase/migrations/0001_initial_schema.sql`, `supabase/seed.sql`, `supabase/README.md`

### Out of Scope (수정 금지 · 제외 대상)

- `backend/`, `frontend/`, `prototype/`
- 실제 Supabase 프로젝트 생성 · 적용, Storage 버킷, `config.toml`

## 3. 기술 및 데이터 스펙 + 핵심 예외 처리

### API

없음

### DB 구조

| 테이블 | 핵심 필드 | 접근 |
| --- | --- | --- |
| `guardians` | `id` (= `auth.users.id`) | 본인 |
| `children` | `consent_guardian_at`, `consent_sensitive_at`, `consent_version`, `sensory_friendly_mode` | 조회 · 삭제: 보호자 본인. 등록 · 수정: `service_role` |
| `toys` | `template_type`, `difficulty`, `config_json`, `is_custom`, `created_by` | 읽기: 기본 교구는 전체, 맞춤 교구는 생성자. 쓰기: `service_role` |
| `play_sessions` | `sound_env_mode` | 보호자 본인 |
| `touch_logs` | 미세 반응 6대 지표, `is_correct` | 보호자 본인 |
| `parent_reports` | `share_token`, `share_expires_at` | 조회: 보호자 본인. 쓰기: `service_role` |
| `media_cache` | `cache_key`, `storage_path` | `service_role` |
| `knowledge_chunks` | `embedding vector(1536)` | `service_role` |

### 데이터 형식

`toys.config_json`은 [002 명세서](002-backend-core.md)의 교구 JSON 구조를 따른다.

### 핵심 예외 처리

| # | 예외 상황 | 대응 방법 |
| --- | --- | --- |
| 1 | 동의 시각 없는 아동 등록 | `NOT NULL` 제약으로 거부 |
| 2 | 다른 보호자의 교구를 가리키는 터치 로그 | RLS `WITH CHECK`로 거부 |
| 3 | 보호자 탈퇴 시 맞춤 교구와 로그의 삭제 순서 | `touch_logs.toy_id` 검사를 트랜잭션 끝으로 지연 |
| 4 | 컬럼과 `config_json`의 템플릿 · 난이도 불일치 | `CHECK` 제약으로 거부 |
| 5 | 로그인 사용자가 교구를 직접 생성 · 수정 · 삭제 | 권한이 없어 거부. 백엔드 검증을 거쳐 `service_role`로 처리 |
| 6 | 로그인 사용자가 아동을 직접 등록 · 수정 | 권한이 없어 거부. 백엔드가 동의를 검증하고 `service_role`로 처리 |
| 7 | 로그인 사용자가 리포트를 직접 생성 · 수정 · 삭제 · 공유 | 권한이 없어 거부. 백엔드가 비진단 원칙을 확인하고 `service_role`로 처리 |

## 4. 인프라 및 환경 설정 변경

| 항목 | 내용 |
| --- | --- |
| 추가할 `.env` 키 | 없음 |
| 신규 패키지 | 없음 (DB 확장 `vector`) |
| Docker / 포트 변경 | 없음 |

## 5. 단계별 작업 목록 (Tasks)

- [x] Step 1: 테이블 8개, 인덱스, 외래키
- [x] Step 2: 권한과 RLS 정책
- [x] Step 3: 기본 교구 5종 시드
- [x] Step 4: `supabase/README.md`
- [x] Step 5: 검증

## 6. 검증 기준 (Verification)

### 실행할 명령어

```bash
# 저장소에 검증 스크립트는 두지 않았다.
# 저장소 밖의 PGlite(pgvector 포함)에 auth 스키마와 역할 대역을 만들고
# 마이그레이션 → 시드(2회) → 역할별 SQL을 실행했다.
```

### 정상 동작 판정 기준

- [x] PGlite 0.6.1(PostgreSQL 19)에서 마이그레이션과 시드가 오류 없이 적용된다
- [x] RLS · 권한 · 제약 조건 · 연쇄 삭제 검사 115건 통과
- [x] 테이블 8개 모두 RLS 활성
- [x] 시드 5건이 002 브랜치의 Pydantic 스키마를 값 변경 없이 통과한다
- [ ] 실제 Supabase 프로젝트 적용 (미실행)

## 7. 구현 메모 (Implementation Notes)

- `children`의 동의 시각 2개는 모두 `NOT NULL`이다. 백엔드 유틸리티는 만 14세 이상에게 법정대리인 동의를 요구하지 않으므로, 14세 이상을 받게 되면 새 마이그레이션이 필요하다.
- 기본 권한 설정에 의존하지 않도록 `REVOKE` 후 `GRANT`한다. `media_cache`, `knowledge_chunks`는 정책 없이 RLS를 켜 서버 전용으로 했다.
- 검증을 건너뛰지 못하도록 `authenticated`에는 `toys`와 `parent_reports`의 `SELECT`, `children`의 `SELECT` · `DELETE`만 부여했다. 백엔드는 `service_role`로 쓰기 전에 소유자를 확인해야 한다.
