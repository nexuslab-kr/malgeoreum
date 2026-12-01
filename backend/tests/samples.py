"""테스트에서 함께 쓰는 교구 · 터치 로그 예시."""

from typing import Any


def _item(identifier: str, label: str, **extra: Any) -> dict[str, Any]:
    return {"id": identifier, "label": label, **extra}


def classification() -> dict[str, Any]:
    return {
        "template_type": "classification",
        "title": "동물과 과일",
        "instruction": "알맞은 바구니에 넣어 보세요",
        "difficulty": 1,
        "categories": [_item("animal", "동물"), _item("fruit", "과일")],
        "items": [
            _item("dog", "강아지", emoji="🐶", answer_index=0),
            _item("apple", "사과", emoji="🍎", answer_index=1),
        ],
    }


def matching() -> dict[str, Any]:
    return {
        "template_type": "matching",
        "title": "같은 탈것 찾기",
        "instruction": "같은 그림을 골라 보세요",
        "difficulty": 2,
        "target": _item("target", "버스", emoji="🚌"),
        "choices": [_item("car", "자동차"), _item("bus", "버스"), _item("boat", "배")],
        "answer_index": 1,
    }


def ordering() -> dict[str, Any]:
    return {
        "template_type": "ordering",
        "title": "손 씻기 순서",
        "instruction": "차례대로 놓아 보세요",
        "difficulty": 1,
        "items": [_item("rinse", "헹구기"), _item("soap", "비누칠"), _item("wet", "물 묻히기")],
        "answer_order": [2, 1, 0],
    }


def sizing() -> dict[str, Any]:
    return {
        "template_type": "sizing",
        "title": "크기 비교",
        "instruction": "작은 것부터 놓아 보세요",
        "difficulty": 2,
        "direction": "ascending",
        "items": [
            _item("elephant", "코끼리", relative_size=3),
            _item("ant", "개미", relative_size=1),
            _item("dog", "강아지", relative_size=2),
        ],
        "answer_order": [1, 2, 0],
    }


def pairing() -> dict[str, Any]:
    return {
        "template_type": "pairing",
        "title": "먹이 짝짓기",
        "instruction": "알맞은 짝을 이어 보세요",
        "difficulty": 1,
        "left_items": [_item("rabbit", "토끼"), _item("monkey", "원숭이")],
        "right_items": [_item("banana", "바나나"), _item("carrot", "당근")],
        "answer_indices": [1, 0],
    }


ALL_TOYS = (classification, matching, ordering, sizing, pairing)


def touch_log(**overrides: Any) -> dict[str, Any]:
    return {
        "toy_id": "11111111-1111-4111-8111-111111111111",
        "sequence_no": 0,
        "first_touch_ms": 1200,
        "hesitation_count": 1,
        "wrong_attempts": 1,
        "wrong_pattern_json": [{"selected_index": 0, "expected_index": 1, "elapsed_ms": 2100}],
        "hint_level": 1,
        "focus_duration_sec": 12.5,
        "is_correct": True,
        **overrides,
    }


def session_upload(**overrides: Any) -> dict[str, Any]:
    return {
        "session_id": "22222222-2222-4222-8222-222222222222",
        "child_id": "33333333-3333-4333-8333-333333333333",
        "sound_env_mode": "low",
        "started_at": "2026-11-30T10:00:00+09:00",
        "ended_at": "2026-11-30T10:10:00+09:00",
        "logs": [touch_log(), touch_log(sequence_no=1, is_correct=False)],
        **overrides,
    }
