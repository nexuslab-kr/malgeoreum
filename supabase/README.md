# Supabase

말걸음의 DB 마이그레이션과 시드입니다. 아직 어떤 Supabase 프로젝트에도 적용하지 않았습니다.

| 파일 | 내용 |
| --- | --- |
| [`migrations/0001_initial_schema.sql`](migrations/0001_initial_schema.sql) | 테이블 8개, 인덱스, 권한, RLS 정책 |
| [`seed.sql`](seed.sql) | 기본 교구 5종 |

## 적용 순서

1. Supabase 프로젝트를 만듭니다. `auth` 스키마와 `anon` · `authenticated` · `service_role` 역할은 Supabase가 제공합니다.
2. `migrations/`의 파일을 **번호 순서대로** 적용합니다. 대시보드의 SQL Editor에 붙여 넣어 실행하거나, Supabase CLI를 설정했다면 `supabase db push`를 사용합니다.
3. [`seed.sql`](seed.sql)을 실행합니다. 여러 번 실행해도 중복되지 않습니다.
4. 대시보드에서 8개 테이블의 RLS가 켜져 있는지 확인합니다.
5. 접속 정보는 `backend/.env`에만 넣습니다. 커밋하지 않습니다.

> `supabase db push`는 파일 이름의 번호를 버전으로 기록합니다. CLI의 `supabase init`(`config.toml`)은 아직 하지 않았습니다.

## 마이그레이션 불변 원칙

- `dev`에 병합했거나 어떤 DB에든 적용한 마이그레이션 파일은 **수정 · 삭제 · 이름 변경하지 않습니다.**
- 스키마를 바꾸려면 다음 번호의 새 파일(`0002_작업명.sql`)을 추가합니다.
- `DROP`처럼 데이터를 잃는 변경은 명세서에 이유와 백업 방법을 적고 승인을 받습니다.

## 접근 규칙

- 보호자는 자기 아동 · 세션 · 로그 · 리포트만 접근합니다.
- 아동의 등록 · 수정은 백엔드(`service_role`)만 할 수 있습니다. 백엔드는 로그인한 보호자와 `guardian_id`가 같은지, 필수 동의가 유효한지 확인한 뒤 저장합니다. 조회와 삭제는 보호자가 직접 할 수 있습니다.
- 기본 교구는 로그인한 사용자 모두가 읽고, 맞춤 교구는 만든 사람만 읽습니다.
- 교구의 생성 · 수정 · 삭제는 백엔드(`service_role`)만 할 수 있습니다. DB는 교구 JSON의 상세 구조와 금지어를 검사하지 않으므로 백엔드 검증을 거쳐 저장합니다.
- `media_cache`와 `knowledge_chunks`는 `service_role`만 접근합니다.
- `service_role` 키는 RLS를 우회하므로 서버에서만 사용합니다. 백엔드는 맞춤 교구를 쓰기 전에 `created_by`가 로그인한 보호자인지 확인해야 합니다.
