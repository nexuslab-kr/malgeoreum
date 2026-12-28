# 프로토타입

정식 프론트엔드(`frontend/`)를 만들 때 비교 기준으로 쓰는 화면 프로토타입입니다.

## 실행

[`nexuslab/nexus-lab.html`](nexuslab/nexus-lab.html)을 브라우저로 엽니다. 화면만 볼 때는 설치나 서버가 필요 없습니다.
글꼴은 Google Fonts에서 불러오므로, 오프라인에서는 기본 글꼴로 보입니다.

### 백엔드와 함께 실행

백엔드 패키지를 설치한 뒤 터미널 두 개에서 실행하고 `http://127.0.0.1:5500/nexus-lab.html`을 엽니다.

```bash
# backend/ 폴더
python -m uvicorn app.main:app --port 8000
# 저장소 루트
python -m http.server 5500 --bind 127.0.0.1 --directory prototype/nexuslab
```

| 화면 동작 | 백엔드 |
| --- | --- |
| 화면 오른쪽 아래 연결 상태 | `GET /health` |
| 맞춤 교구 저장 | `POST /api/v1/toys/validate` (금지어 차단, 캐릭터 이름 치환) |
| 놀이 완료 | `POST /api/v1/sessions/touch-logs/validate` |

백엔드는 검증만 하며 저장하지 않습니다. 서버가 없으면 맞춤 교구를 저장할 수 없습니다. 터치 기록은 보호자가 동의 두 항목을 체크한 경우에만 보냅니다.
파일을 직접 열면(`file://`) 서버에 연결되지 않아 맞춤 교구를 저장할 수 없습니다.

## 파일

| 파일 | 설명 |
| --- | --- |
| `nexuslab/nexus-lab.html` | 진입 파일 |
| `nexuslab/api-bridge.js` | 백엔드 연결 스크립트 |
| `nexuslab/config.js` | 백엔드 주소 (배포 때 덮어씀) |
| `nexuslab/vercel.json` | Vercel 배포 설정 |
| `nexuslab/nexus-lab.js` | React와 앱 코드를 압축한 **빌드 결과물** (화면 · 교구 로직 포함) |
| `nexuslab/nexus-lab.css` | 기본 스타일 |
| `nexuslab/nexus-lab-modern.css` | 기본 스타일을 덮어쓰는 추가 스타일 |

## 주의

- 원본 소스(`.tsx`)는 저장소에 없습니다. 화면을 개선할 때는 `nexus-lab.js`를 직접 수정할 수 있습니다.
- 계정과 학습 기록은 브라우저 `localStorage`에만 저장됩니다. 실제 아동의 개인정보는 입력하지 마세요.
- 데모 계정 정보가 코드에 들어 있습니다. 정식 인증을 만들 때는 가져가지 않습니다.
- 전문가 공유 링크는 요약 데이터를 암호화 없이 URL에 담고 만료되지 않습니다. 정식 구현에서는 다시 설계해야 합니다.
