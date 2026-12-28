# 말걸음 (Malgeoreum)

아이의 언어 발달을 돕는 보호자용 가정 학습 서비스입니다.
디지털 교구로 아이와 함께 놀고, 놀이 기록을 리포트로 확인해 치료실·학교에 전달할 수 있습니다.

> ⚠️ **비진단 원칙:** 말걸음은 아동의 발달·언어 상태를 진단하거나 평가하지 않습니다.
> 기록과 리포트는 참고 자료이며 전문가의 판단을 대신하지 않습니다.

## 현재 상태

**MVP 준비 단계**입니다. 계정과 학습 기록은 브라우저에만 저장됩니다. 백엔드를 함께 실행하면 맞춤 교구와 놀이 기록을 서버에서 검증합니다.

| 기능 | 상태 |
| --- | --- |
| 디지털 교구 30종 (분류하기 · 듣고 고르기 · 짝짓기) | 프로토타입 |
| 맞춤 교구 만들기 | 프로토타입 |
| 학습 리포트, 전문가 공유 | 프로토타입 |
| 집중 환경 분석, 목소리 설정, 아이 프로필 | 프로토타입 |
| AI 가이드 | 준비된 답변만 제공 (AI 미연동) |
| 백엔드 연동 (교구 · 터치 기록 검증) | 구현 (시험 배포는 설정 전) |
| 서버 저장 · DB · 실제 인증 | 미구현 |

> 프로토타입은 빌드된 파일만 있고 원본 소스는 저장소에 없습니다.
> 화면에는 서비스명이 "NEXUS LAB"으로 표시됩니다.

## 프로토타입 실행

저장소를 내려받은 뒤 [`prototype/nexuslab/nexus-lab.html`](prototype/nexuslab/nexus-lab.html)을 브라우저로 엽니다. 설치할 것은 없습니다.
로그인 화면의 **가입 없이 데모 계정으로 체험하기**를 누르면 됩니다.
백엔드와 함께 실행하는 방법은 [`prototype/README.md`](prototype/README.md)를 참고하세요.

실제 아동의 개인정보는 입력하지 마세요.

## 배포 (무료 시험)

`main`에 반영하면 GitHub Actions가 테스트한 뒤 Vercel에 API와 화면을 배포합니다. Vercel의 GitHub 연동은 켜지 않습니다.

1. Vercel에 프로젝트 2개를 만들고 Root Directory를 `backend`, `prototype/nexuslab`으로 지정합니다.
2. API 프로젝트의 환경 변수에 `APP_ENV=production`, `ALLOWED_ORIGINS=<화면 주소>`를 넣습니다.
3. GitHub 저장소 Secrets에 `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID_API`, `VERCEL_PROJECT_ID_WEB`을 넣습니다.
4. GitHub 저장소 Variables에 `MG_API_BASE=<API 주소>`를 넣습니다. (`https://`로 시작하고 끝에 `/` 없음)

토큰은 저장소나 채팅에 적지 않습니다. 배포한 주소는 누구나 접속할 수 있으므로 실제 아동 정보를 넣지 않습니다.

## 폴더 구조

```text
.
├── prototype/nexuslab/   # 화면 프로토타입
├── frontend/             # 정식 프론트엔드 (예정)
├── supabase/             # DB · 인증 설정 (예정)
├── docs/
│   ├── rules.md          # 프로젝트 최우선 규칙
│   ├── workflow.md       # AI 협업 워크플로우 안내
│   └── specs/            # 기능 명세서
├── .claude/              # Claude Code 설정 · 스킬
├── AGENTS.md
└── CLAUDE.md
```

## 개발에 참여하기

1. [`docs/rules.md`](docs/rules.md)를 먼저 읽습니다.
2. `dev`에서 `feat/NNN-작업명` 형식의 브랜치를 만듭니다. (`feature/` 금지)
3. 커밋 메시지는 한국어 `타입: 한 줄 요약` 형식입니다.
4. PR은 `dev`로 보내고 Squash Merge합니다. `dev`에 직접 올리지 않습니다.
5. `.env`와 API 키는 커밋하지 않습니다.

명세서 작성부터 구현까지의 흐름은 [`docs/workflow.md`](docs/workflow.md)를 참고하세요.
