-- 기본 교구 5종 시드
--
-- config_json은 백엔드 교구 스키마(backend/app/schemas/toy.py)를 따릅니다.
-- 고정 id를 사용하므로 여러 번 실행해도 중복되지 않습니다.

INSERT INTO public.toys (id, template_type, difficulty, config_json, is_custom, created_by)
VALUES
(
    'a0000000-0000-4000-8000-000000000001',
    'classification',
    1,
    '{
        "template_type": "classification",
        "title": "동물과 과일 나누기",
        "instruction": "알맞은 바구니에 넣어 보세요",
        "difficulty": 1,
        "categories": [
            {"id": "animal", "label": "동물", "emoji": "🐾"},
            {"id": "fruit", "label": "과일", "emoji": "🧺"}
        ],
        "items": [
            {"id": "dog", "label": "강아지", "emoji": "🐶", "answer_index": 0},
            {"id": "apple", "label": "사과", "emoji": "🍎", "answer_index": 1},
            {"id": "cat", "label": "고양이", "emoji": "🐱", "answer_index": 0},
            {"id": "banana", "label": "바나나", "emoji": "🍌", "answer_index": 1}
        ]
    }'::jsonb,
    false,
    NULL
),
(
    'a0000000-0000-4000-8000-000000000002',
    'matching',
    1,
    '{
        "template_type": "matching",
        "title": "같은 탈것 찾기",
        "instruction": "위와 같은 그림을 골라 보세요",
        "difficulty": 1,
        "target": {"id": "target", "label": "버스", "emoji": "🚌"},
        "choices": [
            {"id": "bus", "label": "버스", "emoji": "🚌"},
            {"id": "bicycle", "label": "자전거", "emoji": "🚲"}
        ],
        "answer_index": 0
    }'::jsonb,
    false,
    NULL
),
(
    'a0000000-0000-4000-8000-000000000003',
    'ordering',
    1,
    '{
        "template_type": "ordering",
        "title": "씨앗이 자라는 순서",
        "instruction": "먼저인 것부터 놓아 보세요",
        "difficulty": 1,
        "items": [
            {"id": "flower", "label": "꽃", "emoji": "🌷"},
            {"id": "seed", "label": "씨앗", "emoji": "🌰"},
            {"id": "sprout", "label": "새싹", "emoji": "🌱"}
        ],
        "answer_order": [1, 2, 0]
    }'::jsonb,
    false,
    NULL
),
(
    'a0000000-0000-4000-8000-000000000004',
    'sizing',
    2,
    '{
        "template_type": "sizing",
        "title": "작은 동물부터",
        "instruction": "작은 것부터 놓아 보세요",
        "difficulty": 2,
        "direction": "ascending",
        "items": [
            {"id": "elephant", "label": "코끼리", "emoji": "🐘", "relative_size": 3},
            {"id": "ant", "label": "개미", "emoji": "🐜", "relative_size": 1},
            {"id": "rabbit", "label": "토끼", "emoji": "🐰", "relative_size": 2}
        ],
        "answer_order": [1, 2, 0]
    }'::jsonb,
    false,
    NULL
),
(
    'a0000000-0000-4000-8000-000000000005',
    'pairing',
    1,
    '{
        "template_type": "pairing",
        "title": "좋아하는 먹이 잇기",
        "instruction": "알맞은 짝을 이어 보세요",
        "difficulty": 1,
        "left_items": [
            {"id": "rabbit", "label": "토끼", "emoji": "🐰"},
            {"id": "monkey", "label": "원숭이", "emoji": "🐵"}
        ],
        "right_items": [
            {"id": "banana", "label": "바나나", "emoji": "🍌"},
            {"id": "carrot", "label": "당근", "emoji": "🥕"}
        ],
        "answer_indices": [1, 0]
    }'::jsonb,
    false,
    NULL
)
ON CONFLICT (id) DO NOTHING;
