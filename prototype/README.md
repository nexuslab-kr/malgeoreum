# 프로토타입

정식 프론트엔드(`frontend/`)를 만들 때 비교 기준으로 쓰는 화면 프로토타입입니다.

## 실행

[`nexuslab/nexus-lab.html`](nexuslab/nexus-lab.html)을 브라우저로 엽니다. 설치나 서버가 필요 없습니다.
글꼴은 Google Fonts에서 불러오므로, 오프라인에서는 기본 글꼴로 보입니다.

## 파일

| 파일 | 설명 |
| --- | --- |
| `nexuslab/nexus-lab.html` | 진입 파일 |
| `nexuslab/nexus-lab.js` | React와 앱 코드를 압축한 **빌드 결과물** (화면 · 교구 로직 포함) |
| `nexuslab/nexus-lab.css` | 기본 스타일 |
| `nexuslab/nexus-lab-modern.css` | 기본 스타일을 덮어쓰는 추가 스타일 |

## 주의

- **원본 소스(`.tsx`)는 저장소에 없습니다.** `nexus-lab.js`는 직접 수정하지 않습니다.
- 계정과 학습 기록은 브라우저 `localStorage`에만 저장됩니다. 실제 아동의 개인정보는 입력하지 마세요.
- 데모 계정 정보가 코드에 들어 있습니다. 정식 인증을 만들 때는 가져가지 않습니다.
- 전문가 공유 링크는 요약 데이터를 암호화 없이 URL에 담고 만료되지 않습니다. 정식 구현에서는 다시 설계해야 합니다.
