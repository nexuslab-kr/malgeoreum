# 아키텍처

말걸음의 전체 구조와 핵심 결정을 기록합니다.

- DB 상세: [`database.md`](database.md)
- API 계약: [`api-spec.md`](api-spec.md)
- 규칙: [`rules.md`](rules.md)

---

## 1. 전체 토폴로지

실선은 목표 구조이며, 아래 [구현 상태](#2-구현-상태)에 현재 있는 것을 구분해 적었습니다.

```mermaid
flowchart LR
    user["보호자 · 아동<br/>(브라우저)"]
    web["Next.js<br/>Vercel"]
    api["FastAPI<br/>OCI 또는 AWS"]
    supa[("Supabase<br/>Auth · Postgres · pgvector · Storage")]
    llm["HAI-GPT Gateway<br/>(OpenAI SDK 호환)"]

    user --> web
    web -- "HTTPS /api/v1" --> api
    web -- "인증" --> supa
    api -- "service_role 또는 사용자 토큰" --> supa
    api -- "마스킹한 텍스트만" --> llm
```

| 구성 요소 | 책임 | 하지 않는 일 |
| --- | --- | --- |
| Next.js (Vercel) | 화면, 놀이 진행, 터치 반응 측정 | LLM 직접 호출, `service_role` 키 보유, 카메라 · 마이크 사용 |
| FastAPI (OCI/AWS) | 가드레일, 교구 검증, 모델 라우팅, 리포트 생성 | 화면 렌더링 |
| Supabase | 인증, 데이터 저장, RLS 격리, 벡터 검색, 파일 저장 | 도메인 검증 (교구 JSON 구조, 금지어) |
| HAI-GPT Gateway | 모델 추론 | 개인정보 수신 |

배포 대상을 OCI와 AWS 중 어느 쪽으로 할지는 **미정**입니다.

## 2. 구현 상태

| 영역 | 상태 |
| --- | --- |
| 설정 로딩, 가드레일, 교구 · 터치 로그 검증 API | 구현 (`backend/`) |
| LLM 클라이언트 (라우팅, 마스킹, Mock) | 구현. 실제 게이트웨이 호출은 확인 전. 이를 쓰는 API는 없음 |
| DB 스키마, RLS, 기본 교구 시드 | 작성 (`supabase/`). 실제 프로젝트 적용 전 |
| 인증 · 인가, 데이터 저장 | 미구현 |
| Storage 캐싱, RAG, 보호자 리포트 | 미구현 |
| `frontend/` | 미구현. 화면 시안은 [`prototype/`](../prototype/README.md) |
| 프로토타입 ↔ 백엔드 | 검증 API 연동 (`prototype/nexuslab/api-bridge.js`) |
| 시험 배포 | 설정 작성 (`.github/workflows/`, Vercel 서울 지역). 첫 배포 전 |

## 3. 백엔드 계층

```text
backend/app/
├── main.py              # 앱 생성, 검증 오류 응답 형식
├── core/
│   ├── config.py        # 환경 변수
│   └── guardrails.py    # 비진단 · PII 마스킹 · 캐릭터 치환 · 동의 검증
├── schemas/             # Pydantic v2 (교구, 터치 로그)
├── services/
│   └── llm_client.py    # LLM 호출의 유일한 통로
└── api/v1/              # HTTP 라우터
```

의존 방향은 `api → services · schemas → core`입니다. `core`는 상위 계층을 참조하지 않습니다.

## 4. AI 호출 구조와 원가 통제

### 4.1 경량 / 추론 라우팅

| 작업 (`LLMTask`) | 등급 | 모델 환경 변수 |
| --- | --- | --- |
| `toy_json` 교구 JSON | 경량 | `LLM_LIGHT_MODEL` |
| `hint` 힌트 | 경량 | `LLM_LIGHT_MODEL` |
| `guardian_report` 보호자 리포트 | 추론 | `LLM_REASONING_MODEL` |
| `rag` 자료 기반 답변 | 추론 | `LLM_REASONING_MODEL` |

호출이 잦은 작업은 경량 모델에, 문맥이 길고 품질이 중요한 작업만 추론 모델에 보냅니다.

### 4.2 호출 파이프라인

```mermaid
flowchart LR
    input["요청 메시지"] --> mask["PII 마스킹"] --> ip["상업 캐릭터 치환"] --> call["모델 호출<br/>(설정이 없으면 Mock)"]
    call --> ip2["상업 캐릭터 치환"] --> nd["비진단 확인<br/>위반 시 차단"] --> val["Pydantic 검증<br/>(교구 JSON)"] --> out["저장 · 응답"]
```

`LLMClient`는 비진단 확인까지 수행합니다. 교구 JSON의 Pydantic 검증은 호출하는 쪽의 책임이며, 생성 API를 만들 때 연결합니다.

### 4.3 원가 통제 전략

| 수단 | 내용 | 상태 |
| --- | --- | --- |
| 모델 라우팅 | 작업별 등급 고정 | 구현 |
| 요청 제한 | 타임아웃 30초, 재시도 2회 | 구현 |
| JSON만 생성 | 화면 코드가 아닌 짧은 교구 JSON만 생성 ([ADR-001](#adr-001-고정-5대-교구-템플릿과-json-주입)) | 스키마 구현 |
| 기본 교구 우선 | 시드 교구는 모델 호출 없이 제공 | 시드 작성 |
| 검증 후 저장 | Pydantic 검증을 통과한 교구만 저장해 재사용 | 계획 |
| Storage 캐싱 | 생성한 음성 · 이미지를 Storage에 두고 `media_cache.cache_key`로 재사용 | 테이블만 작성 |
| 호출 한도 | 사용자별 생성 횟수 제한 | 미정 |

캐시 키에는 개인정보를 넣지 않습니다. 입력(소재, 템플릿, 난이도, 문구)의 해시를 사용합니다.

## 5. 핵심 결정 (ADR)

### ADR-001: 고정 5대 교구 템플릿과 JSON 주입

- **상태:** 채택
- **맥락:** 모델이 화면 코드까지 만들면 품질과 안전성을 보장하기 어렵고 호출 비용이 커집니다.
- **결정:** 교구는 `classification`, `matching`, `ordering`, `sizing`, `pairing` 5종으로 고정합니다. 모델과 보호자는 템플릿에 들어갈 JSON만 만들고, Pydantic v2 스키마(난이도 1~3, 항목 수, 정답 인덱스)가 검증합니다.
- **결과**
  - 장점: 화면 동작을 미리 검증할 수 있고, 잘못된 출력은 저장 전에 거부됩니다. 출력이 짧아 비용이 낮습니다.
  - 단점: 새로운 놀이 방식은 스키마, DB `CHECK` 제약(새 마이그레이션), 화면을 함께 바꿔야 합니다.

### ADR-002: 카메라 · 녹음 미수집과 PII 마스킹

- **상태:** 채택
- **맥락:** 대상이 아동이고 발달 관련 기록은 민감합니다.
- **결정**
  - 카메라 영상과 음성 녹음을 수집하지 않습니다. 반응은 터치 지표로만 기록하며, API는 정의되지 않은 필드를 거부합니다.
  - 외부 AI로 보내기 전에 아동 이름, 생년월일, 전화번호, 주소를 치환합니다.
  - 만 14세 미만은 법정대리인 동의, 민감정보는 별도 동의를 확인합니다.
  - 서비스는 진단하지 않습니다. 금지어가 있는 출력은 차단합니다.
- **결과**
  - 장점: 유출됐을 때의 피해와 보관 의무 범위가 줄어듭니다.
  - 단점: 발화나 표정 기반 기능은 제공할 수 없습니다. 마스킹은 규칙 기반이라 누락될 수 있으므로, 자유 입력을 외부로 보내는 기능은 추가 검토가 필요합니다.

### ADR-003: Supabase에서 AWS로 단계적 이전

- **상태:** 채택 (이전 시점은 미정)
- **맥락:** 초기에는 인증, DB, 저장소를 빠르게 갖추는 것이 중요합니다. 규모나 운영 요건이 커지면 AWS로 옮길 수 있어야 합니다.
- **결정:** MVP는 Supabase를 사용하고, 옮기기 쉽도록 다음을 지킵니다.
  - 스키마는 표준 PostgreSQL과 `pgvector`로 작성하고 SQL 마이그레이션으로만 관리합니다.
  - LLM은 `LLM_BASE_URL`, `LLM_API_KEY`로 추상화합니다.
  - 도메인 규칙은 DB 함수가 아니라 FastAPI에 둡니다.
- **이전 단계 (안)**

| 단계 | 내용 |
| --- | --- |
| 1 | Supabase + FastAPI (현재 목표) |
| 2 | 파일 저장소를 S3 호환 계층 뒤로 분리 |
| 3 | PostgreSQL을 Amazon RDS(`pgvector`)로 이전 |
| 4 | 인증 이전과 `auth.users`, `auth.uid()` 의존 제거 |

- **결과**
  - 장점: 초기 개발이 빠르고 데이터는 PostgreSQL 그대로 옮길 수 있습니다.
  - 단점: RLS 정책과 `guardians.id`가 Supabase 인증에 의존합니다. 4단계에서는 새 마이그레이션과 사용자 이전 계획이 필요합니다.
