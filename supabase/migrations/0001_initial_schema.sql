-- 말걸음 초기 스키마
--
-- 적용된 마이그레이션 파일은 수정하지 않습니다. 변경은 새 번호의 파일로 추가합니다.
-- 전제: Supabase의 auth.users 테이블, auth.uid() 함수, anon · authenticated · service_role 역할
--
-- 카메라 영상과 녹음은 수집하지 않으며 저장할 컬럼도 두지 않습니다.

CREATE EXTENSION IF NOT EXISTS vector;

-- ---------------------------------------------------------------------------
-- 1. 테이블 (외래키 참조 순서대로 생성)
-- ---------------------------------------------------------------------------

-- 보호자. id는 Supabase 인증 사용자 id와 같습니다.
CREATE TABLE public.guardians (
    id           uuid PRIMARY KEY REFERENCES auth.users (id) ON DELETE CASCADE,
    display_name text CHECK (char_length(display_name) BETWEEN 1 AND 40),
    created_at   timestamptz NOT NULL DEFAULT now()
);

-- 아동. 동의 시각이 없으면 행을 만들 수 없습니다.
CREATE TABLE public.children (
    id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    guardian_id           uuid NOT NULL REFERENCES public.guardians (id) ON DELETE CASCADE,
    -- 외부 AI로 보내기 전에 백엔드에서 마스킹합니다.
    display_name          text NOT NULL CHECK (char_length(display_name) BETWEEN 1 AND 20),
    birth_date            date,
    sensory_friendly_mode boolean NOT NULL DEFAULT false,
    -- 법정대리인 동의 시각
    consent_guardian_at   timestamptz NOT NULL,
    -- 민감정보 처리 별도 동의 시각
    consent_sensitive_at  timestamptz NOT NULL,
    -- 동의받은 약관 버전
    consent_version       text NOT NULL CHECK (char_length(consent_version) BETWEEN 1 AND 20),
    created_at            timestamptz NOT NULL DEFAULT now()
);

-- 교구. 기본 교구는 서비스가 등록하고, 맞춤 교구는 보호자가 만듭니다.
CREATE TABLE public.toys (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    template_type text NOT NULL CHECK (
        template_type IN ('classification', 'matching', 'ordering', 'sizing', 'pairing')
    ),
    difficulty    smallint NOT NULL CHECK (difficulty BETWEEN 1 AND 3),
    -- 상세 구조는 백엔드의 Pydantic 스키마가 검증합니다.
    config_json   jsonb NOT NULL,
    is_custom     boolean NOT NULL DEFAULT false,
    created_by    uuid REFERENCES public.guardians (id) ON DELETE CASCADE,
    created_at    timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT toys_owner_matches_kind CHECK (is_custom = (created_by IS NOT NULL)),
    CONSTRAINT toys_config_is_object CHECK (jsonb_typeof(config_json) = 'object'),
    CONSTRAINT toys_config_matches_columns CHECK (
        config_json ->> 'template_type' IS NOT DISTINCT FROM template_type
        AND config_json ->> 'difficulty' IS NOT DISTINCT FROM difficulty::text
    )
);

-- 놀이 세션
CREATE TABLE public.play_sessions (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    child_id       uuid NOT NULL REFERENCES public.children (id) ON DELETE CASCADE,
    sound_env_mode text NOT NULL DEFAULT 'normal' CHECK (sound_env_mode IN ('silent', 'low', 'normal')),
    started_at     timestamptz NOT NULL DEFAULT now(),
    ended_at       timestamptz,
    created_at     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT play_sessions_period CHECK (ended_at IS NULL OR ended_at >= started_at)
);

-- 미세 터치 로그
CREATE TABLE public.touch_logs (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id         uuid NOT NULL REFERENCES public.play_sessions (id) ON DELETE CASCADE,
    -- 기록이 있는 교구는 지울 수 없습니다. 보호자 탈퇴처럼 교구와 기록이 함께
    -- 연쇄 삭제되는 경우를 위해 검사를 트랜잭션 끝으로 미룹니다.
    toy_id             uuid NOT NULL REFERENCES public.toys (id) DEFERRABLE INITIALLY DEFERRED,
    sequence_no        integer NOT NULL CHECK (sequence_no BETWEEN 0 AND 10000),
    -- 미세 반응 6대 지표
    first_touch_ms     integer CHECK (first_touch_ms BETWEEN 0 AND 3600000),
    hesitation_count   integer NOT NULL DEFAULT 0 CHECK (hesitation_count BETWEEN 0 AND 1000),
    wrong_attempts     integer NOT NULL DEFAULT 0 CHECK (wrong_attempts BETWEEN 0 AND 1000),
    wrong_pattern_json jsonb NOT NULL DEFAULT '[]'::jsonb,
    hint_level         smallint NOT NULL DEFAULT 0 CHECK (hint_level BETWEEN 0 AND 3),
    focus_duration_sec numeric(7, 2) NOT NULL CHECK (focus_duration_sec BETWEEN 0 AND 3600),
    -- 결과
    is_correct         boolean NOT NULL,
    created_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT touch_logs_sequence_unique UNIQUE (session_id, sequence_no),
    CONSTRAINT touch_logs_wrong_pattern CHECK (
        CASE
            WHEN jsonb_typeof(wrong_pattern_json) = 'array'
                THEN jsonb_array_length(wrong_pattern_json) <= LEAST(wrong_attempts, 50)
            ELSE false
        END
    ),
    CONSTRAINT touch_logs_untouched CHECK (
        first_touch_ms IS NOT NULL OR (NOT is_correct AND wrong_attempts = 0)
    )
);

-- 보호자 리포트
CREATE TABLE public.parent_reports (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    child_id         uuid NOT NULL REFERENCES public.children (id) ON DELETE CASCADE,
    period_start     date NOT NULL,
    period_end       date NOT NULL,
    content_json     jsonb NOT NULL DEFAULT '{}'::jsonb,
    -- 공유 링크 토큰. 토큰 조회는 백엔드가 service_role로 만료를 확인한 뒤 처리합니다.
    share_token      text UNIQUE CHECK (char_length(share_token) >= 32),
    share_expires_at timestamptz,
    created_at       timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT parent_reports_period CHECK (period_end >= period_start),
    CONSTRAINT parent_reports_share_pair CHECK ((share_token IS NULL) = (share_expires_at IS NULL))
);

-- 생성한 음성 · 이미지의 재사용 캐시. 사용자가 녹음하거나 촬영한 자료는 넣지 않습니다.
CREATE TABLE public.media_cache (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    cache_key    text NOT NULL UNIQUE,
    media_type   text NOT NULL CHECK (media_type IN ('audio', 'image')),
    storage_path text NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT now(),
    expires_at   timestamptz
);

-- RAG 검색용 지식 조각. 개인정보를 넣지 않습니다.
CREATE TABLE public.knowledge_chunks (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source      text NOT NULL,
    chunk_index integer NOT NULL CHECK (chunk_index >= 0),
    content     text NOT NULL,
    embedding   vector(1536),
    metadata    jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at  timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT knowledge_chunks_source_unique UNIQUE (source, chunk_index)
);

-- ---------------------------------------------------------------------------
-- 2. 인덱스
-- UNIQUE 제약이 만드는 인덱스(touch_logs.session_id, share_token, cache_key 등)는 제외합니다.
-- ---------------------------------------------------------------------------

CREATE INDEX children_guardian_id_idx ON public.children (guardian_id);
CREATE INDEX toys_template_difficulty_idx ON public.toys (template_type, difficulty);
CREATE INDEX toys_created_by_idx ON public.toys (created_by) WHERE created_by IS NOT NULL;
CREATE INDEX play_sessions_child_started_idx ON public.play_sessions (child_id, started_at DESC);
CREATE INDEX touch_logs_toy_id_idx ON public.touch_logs (toy_id);
CREATE INDEX parent_reports_child_created_idx ON public.parent_reports (child_id, created_at DESC);
CREATE INDEX media_cache_expires_at_idx ON public.media_cache (expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX knowledge_chunks_embedding_idx
    ON public.knowledge_chunks USING hnsw (embedding vector_cosine_ops);

-- ---------------------------------------------------------------------------
-- 3. 권한
-- 기본 부여 설정에 의존하지 않도록 모두 회수한 뒤 필요한 것만 부여합니다.
-- ---------------------------------------------------------------------------

REVOKE ALL ON
    public.guardians,
    public.children,
    public.toys,
    public.play_sessions,
    public.touch_logs,
    public.parent_reports,
    public.media_cache,
    public.knowledge_chunks
FROM anon, authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON
    public.guardians,
    public.children,
    public.toys,
    public.play_sessions,
    public.touch_logs,
    public.parent_reports
TO authenticated;

GRANT ALL ON
    public.guardians,
    public.children,
    public.toys,
    public.play_sessions,
    public.touch_logs,
    public.parent_reports,
    public.media_cache,
    public.knowledge_chunks
TO service_role;

-- ---------------------------------------------------------------------------
-- 4. RLS (보호자 단위 격리)
-- ---------------------------------------------------------------------------

ALTER TABLE public.guardians ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.children ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.toys ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.play_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.touch_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.parent_reports ENABLE ROW LEVEL SECURITY;
-- 아래 두 테이블은 정책을 두지 않아 service_role만 접근합니다.
ALTER TABLE public.media_cache ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.knowledge_chunks ENABLE ROW LEVEL SECURITY;

CREATE POLICY guardians_own ON public.guardians
    FOR ALL TO authenticated
    USING (id = (SELECT auth.uid()))
    WITH CHECK (id = (SELECT auth.uid()));

CREATE POLICY children_own ON public.children
    FOR ALL TO authenticated
    USING (guardian_id = (SELECT auth.uid()))
    WITH CHECK (guardian_id = (SELECT auth.uid()));

-- 기본 교구는 모든 로그인 사용자가 읽고, 맞춤 교구는 만든 사람만 다룹니다.
CREATE POLICY toys_select ON public.toys
    FOR SELECT TO authenticated
    USING (is_custom = false OR created_by = (SELECT auth.uid()));

CREATE POLICY toys_insert_own ON public.toys
    FOR INSERT TO authenticated
    WITH CHECK (is_custom = true AND created_by = (SELECT auth.uid()));

CREATE POLICY toys_update_own ON public.toys
    FOR UPDATE TO authenticated
    USING (is_custom = true AND created_by = (SELECT auth.uid()))
    WITH CHECK (is_custom = true AND created_by = (SELECT auth.uid()));

CREATE POLICY toys_delete_own ON public.toys
    FOR DELETE TO authenticated
    USING (is_custom = true AND created_by = (SELECT auth.uid()));

CREATE POLICY play_sessions_own ON public.play_sessions
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.children c
            WHERE c.id = play_sessions.child_id AND c.guardian_id = (SELECT auth.uid())
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.children c
            WHERE c.id = play_sessions.child_id AND c.guardian_id = (SELECT auth.uid())
        )
    );

-- 자기 세션의 기록만 다루며, 볼 수 없는 교구를 가리키는 기록은 만들 수 없습니다.
CREATE POLICY touch_logs_own ON public.touch_logs
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1
            FROM public.play_sessions s
            JOIN public.children c ON c.id = s.child_id
            WHERE s.id = touch_logs.session_id AND c.guardian_id = (SELECT auth.uid())
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.play_sessions s
            JOIN public.children c ON c.id = s.child_id
            WHERE s.id = touch_logs.session_id AND c.guardian_id = (SELECT auth.uid())
        )
        AND EXISTS (
            SELECT 1 FROM public.toys t
            WHERE t.id = touch_logs.toy_id
              AND (t.is_custom = false OR t.created_by = (SELECT auth.uid()))
        )
    );

CREATE POLICY parent_reports_own ON public.parent_reports
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.children c
            WHERE c.id = parent_reports.child_id AND c.guardian_id = (SELECT auth.uid())
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.children c
            WHERE c.id = parent_reports.child_id AND c.guardian_id = (SELECT auth.uid())
        )
    );
