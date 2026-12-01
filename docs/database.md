# 데이터베이스

[`0001_initial_schema.sql`](../supabase/migrations/0001_initial_schema.sql)의 현재 상태를 설명합니다. 내용이 다르면 SQL이 기준이며, 이 문서를 고칩니다.

- PostgreSQL (Supabase), 확장: `vector`
- 아직 실제 Supabase 프로젝트에는 적용하지 않았습니다.

---

## 1. 관계

```mermaid
erDiagram
    auth_users ||--o| guardians : "id"
    guardians ||--o{ children : "guardian_id"
    guardians |o--o{ toys : "created_by"
    children ||--o{ play_sessions : "child_id"
    children ||--o{ parent_reports : "child_id"
    play_sessions ||--o{ touch_logs : "session_id"
    toys ||--o{ touch_logs : "toy_id"
```

`media_cache`와 `knowledge_chunks`는 다른 테이블을 참조하지 않습니다.

외래키는 `touch_logs.toy_id`를 제외하고 모두 `ON DELETE CASCADE`입니다. `touch_logs.toy_id`는 삭제를 막으며(`NO ACTION`), 검사를 트랜잭션 끝으로 미룹니다(`DEFERRABLE INITIALLY DEFERRED`). 기록이 있는 교구는 지울 수 없고, 보호자 탈퇴처럼 교구와 기록이 함께 연쇄 삭제되는 경우는 통과합니다.

## 2. 테이블

### 2.1 `guardians` — 보호자

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, FK → `auth.users(id)` | 인증 사용자 id |
| `display_name` | `text` | 1~40자, NULL 허용 | 표시 이름 |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |

### 2.2 `children` — 아동

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, `gen_random_uuid()` | |
| `guardian_id` | `uuid` | NOT NULL, FK → `guardians(id)` | |
| `display_name` | `text` | NOT NULL, 1~20자 | 외부 AI 전송 전 마스킹 대상 |
| `birth_date` | `date` | NULL 허용 | 없으면 백엔드는 만 14세 미만으로 간주 |
| `sensory_friendly_mode` | `boolean` | NOT NULL, `false` | 저자극 모드 |
| `consent_guardian_at` | `timestamptz` | NOT NULL | 법정대리인 동의 시각 |
| `consent_sensitive_at` | `timestamptz` | NOT NULL | 민감정보 별도 동의 시각 |
| `consent_version` | `text` | NOT NULL, 1~20자 | 동의받은 약관 버전 |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |

### 2.3 `toys` — 교구

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, `gen_random_uuid()` | |
| `template_type` | `text` | NOT NULL, 5종 중 하나 | `classification`, `matching`, `ordering`, `sizing`, `pairing` |
| `difficulty` | `smallint` | NOT NULL, 1~3 | |
| `config_json` | `jsonb` | NOT NULL, 객체 | 상세 구조는 [API 문서](api-spec.md#33-교구-json) |
| `is_custom` | `boolean` | NOT NULL, `false` | 맞춤 교구 여부 |
| `created_by` | `uuid` | FK → `guardians(id)` | 맞춤 교구의 생성자 |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |

- `toys_owner_matches_kind`: 맞춤 교구는 `created_by`가 있고, 기본 교구는 없습니다.
- `toys_config_is_object`: `config_json`은 객체입니다.
- `toys_config_matches_columns`: `config_json`의 `template_type`, `difficulty`가 컬럼 값과 같습니다.

### 2.4 `play_sessions` — 놀이 세션

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, `gen_random_uuid()` | |
| `child_id` | `uuid` | NOT NULL, FK → `children(id)` | |
| `sound_env_mode` | `text` | NOT NULL, `'normal'` | `silent`, `low`, `normal` |
| `started_at` | `timestamptz` | NOT NULL, `now()` | |
| `ended_at` | `timestamptz` | `started_at` 이상, NULL 허용 | |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |

### 2.5 `touch_logs` — 미세 터치 로그

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `bigint` | PK, identity | |
| `session_id` | `uuid` | NOT NULL, FK → `play_sessions(id)` | |
| `toy_id` | `uuid` | NOT NULL, FK → `toys(id)` (지연 검사) | |
| `sequence_no` | `integer` | NOT NULL, 0~10000 | 세션 안의 순번 |
| `first_touch_ms` | `integer` | 0~3600000, NULL 허용 | 지표 1: 첫 터치까지 걸린 시간 |
| `hesitation_count` | `integer` | NOT NULL, `0`, 0~1000 | 지표 2: 망설임 횟수 |
| `wrong_attempts` | `integer` | NOT NULL, `0`, 0~1000 | 지표 3: 오답 횟수 |
| `wrong_pattern_json` | `jsonb` | NOT NULL, `'[]'`, 배열 | 지표 4: 오답 선택 기록 |
| `hint_level` | `smallint` | NOT NULL, `0`, 0~3 | 지표 5: 사용한 힌트 단계 |
| `focus_duration_sec` | `numeric(7,2)` | NOT NULL, 0~3600 | 지표 6: 집중 시간(초) |
| `is_correct` | `boolean` | NOT NULL | 결과 |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |

- `touch_logs_sequence_unique`: `(session_id, sequence_no)`는 유일합니다.
- `touch_logs_wrong_pattern`: 배열 길이는 `wrong_attempts` 이하이며 최대 50입니다.
- `touch_logs_untouched`: 터치가 없으면 정답이나 오답 횟수가 있을 수 없습니다.

### 2.6 `parent_reports` — 보호자 리포트

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, `gen_random_uuid()` | |
| `child_id` | `uuid` | NOT NULL, FK → `children(id)` | |
| `period_start` | `date` | NOT NULL | |
| `period_end` | `date` | NOT NULL, `period_start` 이상 | |
| `content_json` | `jsonb` | NOT NULL, `'{}'` | 리포트 본문 (비진단 확인 후 저장) |
| `share_token` | `text` | UNIQUE, 32자 이상, NULL 허용 | 공유 링크 토큰 |
| `share_expires_at` | `timestamptz` | NULL 허용 | `share_token`과 함께 있거나 함께 없음 |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |

만료 확인은 DB가 하지 않습니다. 공유 조회는 백엔드가 만료를 확인한 뒤 처리합니다.

### 2.7 `media_cache` — 생성 미디어 캐시

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, `gen_random_uuid()` | |
| `cache_key` | `text` | NOT NULL, UNIQUE | 개인정보를 넣지 않는 해시 |
| `media_type` | `text` | NOT NULL, `audio` 또는 `image` | |
| `storage_path` | `text` | NOT NULL | Storage 경로 |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |
| `expires_at` | `timestamptz` | NULL 허용 | |

생성한 자료만 저장합니다. 사용자가 녹음하거나 촬영한 자료는 넣지 않습니다.

### 2.8 `knowledge_chunks` — RAG 지식 조각

| 컬럼 | 타입 | 제약 | 설명 |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, `gen_random_uuid()` | |
| `source` | `text` | NOT NULL | 출처 |
| `chunk_index` | `integer` | NOT NULL, 0 이상 | `(source, chunk_index)` 유일 |
| `content` | `text` | NOT NULL | 본문 (개인정보 금지) |
| `embedding` | `vector(1536)` | NULL 허용 | 임베딩 |
| `metadata` | `jsonb` | NOT NULL, `'{}'` | |
| `created_at` | `timestamptz` | NOT NULL, `now()` | |

임베딩 모델은 미정입니다. 1536차원이 아닌 모델을 쓰려면 새 마이그레이션이 필요합니다.

## 3. 인덱스

| 인덱스 | 대상 |
| --- | --- |
| `children_guardian_id_idx` | `children(guardian_id)` |
| `toys_template_difficulty_idx` | `toys(template_type, difficulty)` |
| `toys_created_by_idx` | `toys(created_by)`, 값이 있는 행 |
| `play_sessions_child_started_idx` | `play_sessions(child_id, started_at DESC)` |
| `touch_logs_toy_id_idx` | `touch_logs(toy_id)` |
| `parent_reports_child_created_idx` | `parent_reports(child_id, created_at DESC)` |
| `media_cache_expires_at_idx` | `media_cache(expires_at)`, 값이 있는 행 |
| `knowledge_chunks_embedding_idx` | `knowledge_chunks(embedding)`, HNSW 코사인 |

PK와 UNIQUE 제약의 인덱스는 따로 적지 않았습니다.

## 4. 동의 필드

| 필드 | DB 규칙 | 백엔드 규칙 (`verify_child_consent`) |
| --- | --- | --- |
| `consent_guardian_at` | 필수 | 만 14세 미만(생년월일이 없으면 포함)에게 필수 |
| `consent_sensitive_at` | 필수 | 나이와 관계없이 필수 |
| `consent_version` | 필수 | 검사하지 않음 |

- 백엔드는 동의 시각에 시간대가 있고 현재보다 뒤가 아닌지도 확인합니다. DB는 확인하지 않습니다.
- DB가 백엔드보다 엄격합니다. 만 14세 이상도 법정대리인 동의 시각이 있어야 저장됩니다.
- 아동의 등록 · 수정은 [백엔드만 할 수 있으므로](#5-권한과-rls) 백엔드가 저장 전에 `verify_child_consent`를 호출해야 합니다.
- `verify_child_consent`는 아직 어떤 API에도 연결되지 않았습니다.

## 5. 권한과 RLS

8개 테이블 모두 RLS가 켜져 있습니다. `anon`과 `authenticated`의 권한을 회수한 뒤 필요한 것만 부여합니다.

| 테이블 | `anon` | `authenticated` 권한 | RLS 정책 | `service_role` |
| --- | --- | --- | --- | --- |
| `guardians` | 없음 | CRUD | `guardians_own`: `id = auth.uid()` | 전체 |
| `children` | 없음 | SELECT, DELETE | `children_select_own`, `children_delete_own`: `guardian_id = auth.uid()` | 전체 |
| `toys` | 없음 | SELECT | `toys_select`: 기본 교구이거나 자신이 만든 교구 | 전체 |
| `play_sessions` | 없음 | CRUD | `play_sessions_own`: 자기 아동의 세션 | 전체 |
| `touch_logs` | 없음 | CRUD | `touch_logs_own`: 자기 세션의 기록. 쓰기는 볼 수 있는 교구만 | 전체 |
| `parent_reports` | 없음 | SELECT | `parent_reports_select_own`: 자기 아동의 리포트 | 전체 |
| `media_cache` | 없음 | 없음 | 정책 없음 | 전체 |
| `knowledge_chunks` | 없음 | 없음 | 정책 없음 | 전체 |

**백엔드 전용 쓰기**

| 대상 | `service_role`만 가능 | 백엔드가 확인할 것 |
| --- | --- | --- |
| `toys` | 생성 · 수정 · 삭제 | `created_by`가 로그인한 보호자, 교구 구조와 금지어 |
| `children` | 등록 · 수정 | `guardian_id`가 로그인한 보호자, 필수 동의 |
| `parent_reports` | 생성 · 수정 · 삭제 · 공유 설정 | 자기 아동의 리포트, 본문의 비진단 원칙, 공유 만료 시각 |

- `authenticated`에는 위 동작의 권한과 정책이 없습니다.
- 보호자는 자기 아동을 직접 삭제할 수 있으며, 세션 · 로그 · 리포트가 함께 삭제됩니다.
- 보호자 탈퇴에 따른 맞춤 교구의 연쇄 삭제는 이 권한과 관계없이 동작합니다.

**주의**

- `service_role`은 RLS를 우회합니다. 백엔드가 이 키를 쓸 때는 소유자 확인을 직접 해야 합니다.
- `guardians`, `play_sessions`, `touch_logs`는 보호자가 Supabase API로 직접 쓸 수 있으며, 이때 백엔드 검증을 거치지 않습니다. 예를 들어 DB는 `wrong_pattern_json`의 항목 구조를 검사하지 않습니다. 연동 전에 쓰기 경로를 정해야 합니다.

## 6. 마이그레이션 불변 원칙

- `dev`에 병합했거나 어떤 DB에든 적용한 마이그레이션은 수정 · 삭제 · 이름 변경하지 않습니다.
- 변경은 다음 번호의 새 파일로 추가하고, 같은 작업에서 이 문서를 갱신합니다.
- 데이터를 잃는 변경은 명세서에 이유와 백업 방법을 적고 승인을 받습니다.

적용 순서는 [`supabase/README.md`](../supabase/README.md)를 따릅니다.
