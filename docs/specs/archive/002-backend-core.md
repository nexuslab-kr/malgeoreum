# [002] 백엔드 코어: FastAPI 뼈대 · 가드레일 · 교구 JSON 검증

> - **작성일:** 2026-11-30
> - **작성자:** JohnblStar
> - **브랜치:** `feat/002-backend-core`
> - **상태:** 완료
> - **위치:** 작성 · 구현 중에는 `docs/specs/active/`, 완료 후 `docs/specs/archive/`

---

## 1. 목표 (Goal)

- API 키와 DB 연동 없이 로컬에서 기동 · 검증되는 FastAPI 백엔드 뼈대를 만든다.
- 비진단 · PII 마스킹 · 상업 캐릭터 치환 · 동의 검증 가드레일과 교구 · 터치 로그 스키마를 코드와 테스트로 고정한다.

## 2. 범위 (In / Out of Scope)

### In Scope (구현 대상)

- `backend/` 전체: 설정, 가드레일, Pydantic v2 스키마, LLM 클라이언트, API, pytest

### Out of Scope (수정 금지 · 제외 대상)

- `frontend/`, `prototype/`, `supabase/`
- Supabase 연동, 실제 LLM 호출, 인증 · 인가, 데이터 저장

## 3. 기술 및 데이터 스펙 + 핵심 예외 처리

### API

| Method | Endpoint | 설명 | Request | Response |
| --- | --- | --- | --- | --- |
| GET | `/health` | 헬스체크 | 없음 | `status`, `app_env`, `llm_mode` |
| POST | `/api/v1/toys/validate` | 교구 JSON 검증 | 교구 설정 | `valid`, `template_type`, `difficulty`, `config`, `substituted_keywords` |
| POST | `/api/v1/sessions/touch-logs/validate` | 터치 로그 일괄 검증 (저장 안 함) | 세션 + `logs` 1~200개 | `status`, `session_id`, `accepted_count`, `correct_count` |

### DB 구조

없음

### 데이터 형식

난이도별 항목 수와 정답 표현입니다. 정답은 0부터 시작하는 인덱스입니다.

| 템플릿 | 정답 필드 | 난이도 1 | 난이도 2 | 난이도 3 |
| --- | --- | --- | --- | --- |
| `classification` | `items[].answer_index` | 바구니 2, 항목 2~4 | 바구니 2, 항목 4~6 | 바구니 2~3, 항목 6~8 |
| `matching` | `answer_index` | 보기 2 | 보기 3 | 보기 4 |
| `ordering` | `answer_order` | 2~3개 | 3~4개 | 4~5개 |
| `sizing` | `answer_order` (`relative_size`, `direction`과 일치) | 2개 | 3개 | 4~5개 |
| `pairing` | `answer_indices` | 2쌍 | 3쌍 | 4~5쌍 |

```json
{
  "template_type": "matching",
  "title": "같은 탈것 찾기",
  "instruction": "같은 그림을 골라 보세요",
  "difficulty": 1,
  "target": { "id": "target", "label": "버스", "emoji": "🚌" },
  "choices": [
    { "id": "car", "label": "자동차" },
    { "id": "bus", "label": "버스" }
  ],
  "answer_index": 1
}
```

### 핵심 예외 처리

| # | 예외 상황 | 대응 방법 |
| --- | --- | --- |
| 1 | LLM 설정이 없음 | Mock 응답. `production`에서는 `LLMConfigurationError` |
| 2 | 금지어 포함 (교구 JSON, LLM 출력) | 교구는 422, LLM 출력은 `NonDiagnosticViolation` |
| 3 | 검증 실패 응답에 개인정보 포함 | 입력값을 응답에 싣지 않음 |
| 4 | 정의되지 않은 필드 (녹음 · 영상 등) | 거부 |
| 5 | 생년월일을 모름 | 만 14세 미만으로 간주 |

## 4. 인프라 및 환경 설정 변경

| 항목 | 내용 |
| --- | --- |
| 추가할 `.env` 키 | `APP_ENV`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_LIGHT_MODEL`, `LLM_REASONING_MODEL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` |
| 신규 패키지 | `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `openai`, (개발) `pytest`, `httpx` |
| Docker / 포트 변경 | 없음 |

## 5. 단계별 작업 목록 (Tasks)

- [x] Step 1: 프로젝트 구조, 설정, `.env.example`
- [x] Step 2: 가드레일 4종
- [x] Step 3: 교구 5종 · 터치 로그 스키마
- [x] Step 4: LLM 클라이언트
- [x] Step 5: API 3개
- [x] Step 6: pytest 작성 및 검증

## 6. 검증 기준 (Verification)

### 실행할 명령어

```bash
cd backend
python -m pip install -e ".[dev]"
python -m pytest -v
python -m uvicorn app.main:app
```

### 정상 동작 판정 기준

- [x] `pytest -v` 전원 통과 (206건, Python 3.11.18)
- [x] `uvicorn app.main:app` 기동, `/health` 200 응답
- [x] 설정값 없이 기동

## 7. 구현 메모 (Implementation Notes)

- 환경 변수에 `LLM_LIGHT_MODEL`, `LLM_REASONING_MODEL`을 추가했다. 모델 이름을 코드에 고정하지 않기 위해서다. `backend/.env.example`에는 키별 설명을 주석으로 달았다.
- PII 마스킹과 캐릭터 치환은 규칙 기반이라 한계가 있다. 아동 실명은 `child_names`로 넘겨야 하며, 라벨 없는 이름 · 건물명 · 목록에 없는 IP는 통과할 수 있다.
- 금지어는 부분 문자열로 검사해 "치료실"도 차단한다. "치료실 전달" 문구가 필요하면 허용 목록 결정이 필요하다.
- 동의 검증 유틸리티는 아직 어떤 API에도 연결하지 않았다. 인증 · 저장 API를 만들 때 연결해야 한다.
