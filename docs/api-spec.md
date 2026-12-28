# API 명세

| 구분 | 의미 |
| --- | --- |
| **구현** | `backend/`에 있고 테스트가 있습니다. |
| **계획** | MVP 계약 초안입니다. 코드가 없으며 구현 명세서에서 확정합니다. |

- 형식: JSON (UTF-8)
- 버전 접두사: `/api/v1` (`/health`는 예외)
- 자동 문서: 서버 실행 후 `/docs`
- CORS: `APP_ENV=local`은 `http://127.0.0.1:5500`, `http://localhost:5500`만 허용. 그 외 환경은 `ALLOWED_ORIGINS`의 주소만 허용

---

## 1. 공통

### 1.1 인증

| 구분 | 내용 |
| --- | --- |
| 구현 | 인증 없음. 현재 엔드포인트는 데이터를 저장하거나 조회하지 않습니다. |
| 계획 | `Authorization: Bearer <Supabase access token>`. `/health`와 공유 리포트 조회만 예외 |

### 1.2 오류 응답

검증 실패는 다음 형식입니다. 개인정보가 되돌아가지 않도록 입력값은 싣지 않습니다.

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "요청 형식이 올바르지 않습니다",
    "details": [
      {
        "loc": ["body", "logs", 0, "hint_level"],
        "type": "less_than_equal",
        "msg": "Input should be less than or equal to 3"
      }
    ]
  }
}
```

| HTTP | `code` | 상황 | 상태 |
| --- | --- | --- | --- |
| 422 | `VALIDATION_ERROR` | 스키마 위반, 잘못된 JSON, 교구 JSON의 금지어 | 구현 |
| 404 / 405 | (없음) `{"detail": "Not Found"}` | 없는 경로 · 메서드 | 구현 (FastAPI 기본) |
| 401 | `UNAUTHORIZED` | 토큰 없음 · 만료 | 계획 |
| 403 | `CONSENT_REQUIRED` | 필수 동의 없음 (`ConsentError`) | 계획 |
| 404 | `NOT_FOUND` | 없거나 접근할 수 없는 자원 | 계획 |
| 409 | `CONFLICT` | 같은 세션 · 순번의 중복 저장, 기록이 있는 교구 삭제 | 계획 |
| 410 | `SHARE_EXPIRED` | 만료된 공유 링크 | 계획 |
| 429 | `RATE_LIMITED` | 생성 한도 초과 | 계획 |
| 502 | `LLM_UPSTREAM_ERROR` | 게이트웨이 실패 (`LLMRequestError`) | 계획 |
| 502 | `NON_DIAGNOSTIC_VIOLATION` | 모델 응답에 금지어 (`NonDiagnosticViolation`) | 계획 |
| 503 | `LLM_NOT_CONFIGURED` | LLM 설정 없음 (`LLMConfigurationError`) | 계획 |

## 2. 가드레일 적용 지점

| 가드레일 | 구현된 적용 지점 | 계획 |
| --- | --- | --- |
| 비진단 (금지어: 진단, 판정, 치료, 장애 정도, 처방, 완치) | 교구 JSON의 `title`, `instruction`, `label` · LLM 클라이언트의 응답 | 리포트 · 힌트 · RAG 응답 저장 전 |
| PII 마스킹 | LLM 클라이언트의 요청 메시지 | 아동 실명을 `child_names`로 전달 |
| 상업 캐릭터 치환 | 교구 JSON 문구 · LLM 요청과 응답 | 보호자 자유 입력 저장 전 |
| 동의 확인 | 함수만 구현 (`verify_child_consent`) | 아동 등록 · 수정, 세션 · 로그 저장, 리포트 생성 전 |
| 카메라 · 녹음 미수집 | 터치 로그의 정의되지 않은 필드 거부, LLM 메시지는 텍스트만 | 파일 업로드 API를 만들지 않음 |

- 금지어는 부분 문자열로 검사합니다. "치료실"처럼 금지어가 들어간 단어도 차단됩니다.
- 마스킹과 치환은 규칙 기반입니다. 라벨 없는 이름, 건물명, 목록에 없는 상업 IP는 통과할 수 있습니다.

## 3. 구현된 엔드포인트

### 3.1 `GET /health`

**200**

```json
{ "status": "ok", "app_env": "local", "llm_mode": "dry_run" }
```

| 필드 | 값 |
| --- | --- |
| `app_env` | `local`, `test`, `staging`, `production` |
| `llm_mode` | `LLM_BASE_URL`과 `LLM_API_KEY`가 있으면 `live`, 아니면 `dry_run` |

### 3.2 `POST /api/v1/toys/validate`

교구 JSON을 검증하고 상업 캐릭터를 치환한 설정을 돌려줍니다. 저장하지 않습니다.

**Request** — [교구 JSON](#33-교구-json)

```json
{
  "template_type": "matching",
  "title": "뽀로로 버스 찾기",
  "instruction": "같은 그림을 골라 보세요",
  "difficulty": 2,
  "target": { "id": "target", "label": "버스", "emoji": "🚌" },
  "choices": [
    { "id": "car", "label": "자동차" },
    { "id": "bus", "label": "버스" },
    { "id": "boat", "label": "배" }
  ],
  "answer_index": 1
}
```

**200**

```json
{
  "valid": true,
  "template_type": "matching",
  "difficulty": 2,
  "config": {
    "template_type": "matching",
    "title": "아기 공룡 버스 찾기",
    "instruction": "같은 그림을 골라 보세요",
    "difficulty": 2,
    "target": { "id": "target", "label": "버스", "emoji": "🚌" },
    "choices": [
      { "id": "car", "label": "자동차", "emoji": null },
      { "id": "bus", "label": "버스", "emoji": null },
      { "id": "boat", "label": "배", "emoji": null }
    ],
    "answer_index": 1
  },
  "substituted_keywords": ["뽀로로"]
}
```

**422** — 금지어가 있는 경우

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "요청 형식이 올바르지 않습니다",
    "details": [
      {
        "loc": ["body", "matching", "title"],
        "type": "value_error",
        "msg": "Value error, 비진단 원칙 위반 표현이 포함되어 있습니다: 진단"
      }
    ]
  }
}
```

### 3.3 교구 JSON

공통 필드

| 필드 | 타입 | 제약 |
| --- | --- | --- |
| `template_type` | string | 5종 중 하나 |
| `title` | string | 1~40자 (치환 후) |
| `instruction` | string | 1~100자 |
| `difficulty` | integer | 1~3 |

항목 객체: `id`(`a-z 0-9 _ -`, 1~32자), `label`(1~20자), `emoji`(선택, 1~16자, 글자 불가). 정의되지 않은 필드는 거부하며, 숫자를 문자열로 보내면 거부합니다. 목록 안에서 `id`와 `label`은 중복될 수 없습니다.

| 템플릿 | 고유 필드 | 정답 규칙 | 난이도 1 / 2 / 3 |
| --- | --- | --- | --- |
| `classification` | `categories[]`, `items[]` (`answer_index` 포함) | `answer_index`는 `categories` 인덱스. 모든 바구니에 항목 1개 이상 | 바구니 2 / 2 / 2~3, 항목 2~4 / 4~6 / 6~8 |
| `matching` | `target`, `choices[]`, `answer_index` | `choices` 인덱스 | 보기 2 / 3 / 4 |
| `ordering` | `items[]`, `answer_order[]` | 첫 차례부터 `items` 인덱스를 한 번씩 | 2~3 / 3~4 / 4~5 |
| `sizing` | `direction`(`ascending`, `descending`), `items[]` (`relative_size` 1~5, 서로 다름), `answer_order[]` | `relative_size`와 `direction`에 일치 | 2 / 3 / 4~5 |
| `pairing` | `left_items[]`, `right_items[]`, `answer_indices[]` | `left_items[i]`의 짝은 `right_items[answer_indices[i]]`. 1:1. 좌우 `id`도 겹치지 않음 | 2 / 3 / 4~5쌍 |

예시는 [`seed.sql`](../supabase/seed.sql)에 5종 모두 있습니다.

### 3.4 `POST /api/v1/sessions/touch-logs/validate`

세션의 터치 로그 묶음을 검증합니다. 저장하지 않습니다.

**Request**

```json
{
  "session_id": "22222222-2222-4222-8222-222222222222",
  "child_id": "33333333-3333-4333-8333-333333333333",
  "sound_env_mode": "low",
  "started_at": "2026-11-30T10:00:00+09:00",
  "ended_at": "2026-11-30T10:10:00+09:00",
  "logs": [
    {
      "toy_id": "11111111-1111-4111-8111-111111111111",
      "sequence_no": 0,
      "first_touch_ms": 1200,
      "hesitation_count": 1,
      "wrong_attempts": 1,
      "wrong_pattern_json": [
        { "selected_index": 0, "expected_index": 1, "elapsed_ms": 2100 }
      ],
      "hint_level": 1,
      "focus_duration_sec": 12.5,
      "is_correct": true
    }
  ]
}
```

| 필드 | 제약 |
| --- | --- |
| `sound_env_mode` | `silent`, `low`, `normal` |
| `started_at`, `ended_at` | 시간대 필수. `ended_at`은 선택이며 `started_at` 이상 |
| `logs` | 1~200개, `sequence_no` 중복 불가 |
| `sequence_no` | 0~10000 |
| `first_touch_ms` | 0~3600000 또는 `null`. `null`이면 정답 · 오답 기록 불가 |
| `hesitation_count`, `wrong_attempts` | 0~1000 |
| `wrong_pattern_json` | 선택, 최대 50개, `wrong_attempts` 이하. 인덱스 0~100, `elapsed_ms` 0~3600000 |
| `hint_level` | 0~3 |
| `focus_duration_sec` | 0~3600 |
| `is_correct` | boolean |

**200**

```json
{
  "status": "validated",
  "session_id": "22222222-2222-4222-8222-222222222222",
  "accepted_count": 1,
  "correct_count": 1
}
```

## 4. 계획 중인 MVP API

> 아래는 모두 **미구현 초안**입니다. 모든 항목은 인증이 필요하며(공유 리포트 조회 제외), 다른 보호자의 자원은 `404`로 응답합니다.

교구 · 리포트의 쓰기(공유 설정 포함)와 아동의 등록 · 수정은 DB에서 [백엔드만 가능](database.md#5-권한과-rls)합니다. 아래 API가 `service_role`로 쓰며, RLS를 우회하므로 소유자 확인을 직접 해야 합니다. 기본 교구는 이 API로 바꿀 수 없습니다.

| Method | Path | 설명 | 주요 오류 | 가드레일 |
| --- | --- | --- | --- | --- |
| POST | `/api/v1/children` | 아동 등록 | 403, 422 | 동의 확인 |
| GET | `/api/v1/children` | 아동 목록 | 401 | |
| PATCH | `/api/v1/children/{child_id}` | 아동 정보 · 동의 수정 | 403, 404, 422 | 소유자 확인, 동의 확인 |
| DELETE | `/api/v1/children/{child_id}` | 아동과 관련 기록 삭제 | 404 | |
| GET | `/api/v1/toys` | 교구 목록 (`template_type`, `difficulty` 필터) | 422 | |
| POST | `/api/v1/toys/generate` | 맞춤 교구 생성 | 403, 429, 502, 503 | 마스킹, 치환, 비진단, 교구 검증 |
| POST | `/api/v1/toys` | 맞춤 교구 저장 | 422 | 교구 검증 |
| PUT | `/api/v1/toys/{toy_id}` | 맞춤 교구 수정 | 404, 422 | 소유자 확인, 교구 검증 |
| DELETE | `/api/v1/toys/{toy_id}` | 맞춤 교구 삭제 | 404, 409 | 소유자 확인 |
| POST | `/api/v1/sessions/touch-logs` | 터치 로그 저장 | 403, 404, 409, 422 | 동의 확인 |
| POST | `/api/v1/hints` | 힌트 생성 | 429, 502, 503 | 마스킹, 치환, 비진단 |
| POST | `/api/v1/reports` | 보호자 리포트 생성 | 403, 429, 502, 503 | 동의 확인, 마스킹, 비진단 |
| GET | `/api/v1/reports/{report_id}` | 리포트 조회 | 404 | |
| DELETE | `/api/v1/reports/{report_id}` | 리포트 삭제 | 404 | 소유자 확인 |
| POST | `/api/v1/reports/{report_id}/share` | 공유 링크 발급 | 404 | 소유자 확인, 만료 시각 필수 |
| DELETE | `/api/v1/reports/{report_id}/share` | 공유 해제 | 404 | 소유자 확인 |
| GET | `/api/v1/shared-reports/{share_token}` | 공유 리포트 조회 (인증 없음) | 404, 410 | 식별 정보 최소화 |

### 4.1 요청 · 응답 초안

**`POST /api/v1/children`**

```json
{
  "display_name": "하늘",
  "birth_date": "2020-05-01",
  "sensory_friendly_mode": true,
  "consent_guardian_at": "2026-11-30T09:00:00+09:00",
  "consent_sensitive_at": "2026-11-30T09:00:00+09:00",
  "consent_version": "v1"
}
```

`201` → 요청 필드에 `id`, `created_at` 추가. `GET /api/v1/children`은 `{ "items": [ ... ] }`

**`PATCH /api/v1/children/{child_id}`** — 바꿀 필드만 보냅니다.

```json
{ "sensory_friendly_mode": false }
```

`200` → 등록 응답과 같은 형식. 수정 후의 동의 상태도 확인합니다.

**`GET /api/v1/toys`** — `200`

```json
{
  "items": [
    {
      "id": "a0000000-0000-4000-8000-000000000002",
      "template_type": "matching",
      "difficulty": 1,
      "is_custom": false,
      "config": { "...": "교구 JSON" }
    }
  ]
}
```

**`POST /api/v1/toys/generate`**

```json
{ "child_id": "<uuid>", "template_type": "matching", "difficulty": 1, "topic": "탈것" }
```

`200` → [`/toys/validate`](#32-post-apiv1toysvalidate)의 응답과 같은 형식. 저장은 `POST /api/v1/toys`에 `config`를 보냅니다(`201`, 목록 항목 형식). 수정(`PUT`)도 같은 본문을 보내며 `200`으로 응답합니다.

**`POST /api/v1/sessions/touch-logs`** — 요청은 [검증 API](#34-post-apiv1sessionstouch-logsvalidate)와 같음

```json
{ "status": "saved", "session_id": "<uuid>", "accepted_count": 1, "correct_count": 1 }
```

**`POST /api/v1/hints`**

```json
{ "child_id": "<uuid>", "toy_id": "<uuid>", "hint_level": 1 }
```

`200` → `{ "hint_level": 1, "text": "그림을 한 번 더 천천히 살펴볼까요?" }`

**`POST /api/v1/reports`**

```json
{ "child_id": "<uuid>", "period_start": "2026-11-01", "period_end": "2026-11-30" }
```

`201`

```json
{
  "id": "<uuid>",
  "child_id": "<uuid>",
  "period_start": "2026-11-01",
  "period_end": "2026-11-30",
  "content": { "summary": "놀이 기록 요약 (참고 자료)" },
  "created_at": "2026-11-30T10:00:00+09:00"
}
```

**`POST /api/v1/reports/{report_id}/share`**

```json
{ "expires_in_days": 7 }
```

`200` → `{ "share_token": "<32자 이상>", "share_expires_at": "2026-12-07T10:00:00+09:00" }`

**삭제 요청**은 `204`이며 본문이 없습니다.
