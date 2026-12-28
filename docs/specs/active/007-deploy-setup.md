# [007] 무료 시험 배포 준비 (Vercel + GitHub Actions)

> - **작성일:** 2026-12-28
> - **작성자:** Claude Code (사용자 요청)
> - **브랜치:** `chore/007-deploy-setup`
> - **상태:** 구현 중
> - **위치:** 작성 · 구현 중에는 `docs/specs/active/`, 완료 후 `docs/specs/archive/`

---

## 1. 목표 (Goal)

- 프로토타입 화면과 검증 API를 Vercel 무료(Hobby) 요금제에 올려 공개 주소에서 시험합니다.
- `main`에 반영하면 GitHub Actions가 테스트 후 자동 배포합니다.

## 2. 범위 (In / Out of Scope)

### In Scope (구현 대상)

- 화면의 API 주소와 백엔드의 허용 주소를 환경별로 설정
- Vercel 프로젝트 2개 설정 (화면, API), 서버 지역 서울(`icn1`)
- PR 테스트 워크플로와 `main` 배포 워크플로
- 배포 환경에 맞는 동의 문구

### Out of Scope (수정 금지 · 제외 대상)

- Supabase 연결, 로그인, 서버 저장 (명세서 008에서 다룹니다)
- LLM 연동, `frontend/`(Next.js), 서비스명 변경, 유료 요금제, 사용자 도메인
- `supabase/migrations/`

## 3. 기술 및 데이터 스펙 + 핵심 예외 처리

### 구성

| Vercel 프로젝트 | Root Directory | 내용 |
| --- | --- | --- |
| 화면 | `prototype/nexuslab` | 정적 파일. `/`는 `nexus-lab.html`로 연결 |
| API | `backend` | FastAPI. `app/main.py`와 `pyproject.toml`을 자동 인식, Python 3.12 |

배포는 Vercel CLI(`vercel pull` → `vercel build --prod` → `vercel deploy --prebuilt --prod`)로만 합니다.
Vercel의 GitHub 연동은 켜지 않습니다.

### API

엔드포인트는 바뀌지 않습니다. CORS 허용 주소만 바뀝니다.

| 환경 | 허용 주소 |
| --- | --- |
| `local` | `http://127.0.0.1:5500`, `http://localhost:5500` (지금과 같음) |
| 그 외 | `ALLOWED_ORIGINS`에 적은 주소만. 비어 있으면 모두 거부 |

### 화면 설정

- 새 파일 `prototype/nexuslab/config.js`: `window.MG_CONFIG = { apiBase: "http://127.0.0.1:8000" }`
- 배포 워크플로가 저장소 변수 `MG_API_BASE` 값으로 이 파일을 덮어씁니다.
- 첫 호출 지연을 고려해 요청 제한 시간을 4초에서 10초로 늘립니다.
- 상태 확인은 15초에서 60초 간격으로 바꾸고, 화면이 보일 때만 호출합니다.

### 동의 문구

- 배포 환경에서는 "이 컴퓨터의 말걸음 서버" 대신 "서울에 있는 Vercel 서버"로 안내합니다.
- 문구가 바뀌므로 동의 버전을 `v2`로 올려 다시 동의받습니다.

### DB 구조

없음

### 핵심 예외 처리

| # | 예외 상황 | 대응 방법 |
| --- | --- | --- |
| 1 | `MG_API_BASE`가 비어 있음 | 배포 중단 |
| 2 | 테스트 실패 | 배포하지 않음 |
| 3 | 배포 후 `/health` 실패 | 워크플로를 실패로 표시. 되돌리기는 Vercel 대시보드에서 수동 |
| 4 | API 응답 지연 · 실패 | 기존대로 교구를 저장하지 않고 안내 |

### 알려진 위험

- 검증 API는 인증 없이 공개됩니다. 저장은 하지 않지만 누구나 호출해 무료 사용량을 쓸 수 있습니다.
- Hobby는 비상업 용도로 제한된다고 알려져 있습니다. 사업용이면 [Vercel 약관](https://vercel.com/legal/terms)을 먼저 확인합니다.
- 동의 문구는 법률 검토 전 초안입니다. **시험에는 실제 아동 정보를 넣지 않습니다.**

## 4. 인프라 및 환경 설정 변경

| 항목 | 내용 |
| --- | --- |
| 추가할 `.env` 키 | `ALLOWED_ORIGINS` |
| Vercel 환경 변수 (API) | `APP_ENV=production`, `ALLOWED_ORIGINS` |
| GitHub Secrets | `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID_WEB`, `VERCEL_PROJECT_ID_API` |
| GitHub Variables | `MG_API_BASE` |
| 신규 패키지 | 없음 (워크플로에서 Vercel CLI 설치) |
| Docker / 포트 변경 | 없음 |

### 사용자가 직접 할 일

토큰은 채팅이나 저장소에 붙여 넣지 않고 GitHub 설정 화면에 직접 입력합니다.

1. Vercel 계정을 만들고 프로젝트 2개를 만든 뒤 Root Directory를 위 표대로 지정합니다.
2. API 프로젝트에 환경 변수를 넣습니다.
3. Vercel 토큰과 ID를 GitHub 저장소의 Secrets에, API 주소를 Variables에 넣습니다.

## 5. 단계별 작업 목록 (Tasks)

- [x] Step 1: `ALLOWED_ORIGINS` 설정과 CORS 테스트 (`backend/app/core/config.py`, `app/main.py`, `.env.example`, `tests/test_api.py`)
- [x] Step 2: 화면 설정 분리와 동의 문구 (`config.js` 생성, `api-bridge.js`, `nexus-lab.html`)
- [x] Step 3: Vercel 설정 (`backend/vercel.json`, `prototype/nexuslab/vercel.json`: 지역, `/` 연결, 검색 노출 차단)
- [x] Step 4: 워크플로 (`.github/workflows/ci.yml`, `deploy.yml`)
- [x] Step 5: 문서 동기화 (`README.md`, `prototype/README.md`, `docs/architecture.md`, `docs/api-spec.md`)
- [ ] Step 6: 사용자 설정 후 `dev` → `main` 배포 PR, 공개 주소 확인

## 6. 검증 기준 (Verification)

### 실행할 명령어

```bash
# Test (backend/ 폴더)
python -m pytest -v
# 문법 확인 (저장소 루트)
node --check prototype/nexuslab/api-bridge.js
node --check prototype/nexuslab/config.js
# Build, Lint: 없음
```

### 정상 동작 판정 기준

- [ ] 기존 테스트와 CORS 테스트 통과
- [ ] 로컬 실행이 지금과 같이 동작
- [ ] PR에서 테스트 워크플로가 실행됨
- [ ] `main` 반영 후 두 프로젝트가 배포되고 `/health`가 200
- [ ] 공개 주소에서 맞춤 교구 저장, 동의 후 터치 기록 확인
- [ ] 허용하지 않은 주소의 브라우저 요청은 거부됨

## 7. 구현 메모 (Implementation Notes)

- 2026-12-28: `prototype/nexuslab/`을 `frontend/`로 옮기고 배포를 Vercel GitHub 연동으로 바꿨습니다. 위 본문의 옛 경로와 CLI 배포 방식은 당시 계획입니다. GitHub 배포 워크플로는 수동 실행 전용입니다.
