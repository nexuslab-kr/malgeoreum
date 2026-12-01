from typing import Any

import pytest
import samples
from pydantic import ValidationError

from app.schemas.toy import TemplateType, toy_config_adapter


def validate(payload: dict[str, Any]):
    return toy_config_adapter.validate_python(payload)


def test_templates_are_fixed_to_five() -> None:
    assert [template.value for template in TemplateType] == [
        "classification",
        "matching",
        "ordering",
        "sizing",
        "pairing",
    ]
    assert {factory()["template_type"] for factory in samples.ALL_TOYS} == set(TemplateType)


@pytest.mark.parametrize("factory", samples.ALL_TOYS)
def test_valid_toy(factory) -> None:
    assert validate(factory()).template_type == factory()["template_type"]


@pytest.mark.parametrize("factory", samples.ALL_TOYS)
@pytest.mark.parametrize(
    "changes",
    [
        {"difficulty": 0},
        {"difficulty": 4},
        {"difficulty": "1"},
        {"title": ""},
        {"instruction": "가" * 101},
        {"unknown_field": 1},
    ],
)
def test_common_rules(factory, changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        validate({**factory(), **changes})


def _case(factory, mutate) -> dict[str, Any]:
    payload = factory()
    mutate(payload)
    return payload


INVALID_CASES = {
    # classification
    "분류: 정답 인덱스 범위 초과": _case(
        samples.classification, lambda p: p["items"][0].update(answer_index=2)
    ),
    "분류: 음수 정답 인덱스": _case(
        samples.classification, lambda p: p["items"][0].update(answer_index=-1)
    ),
    "분류: 비어 있는 바구니": _case(
        samples.classification, lambda p: p["items"][1].update(answer_index=0)
    ),
    "분류: 항목 수 부족": _case(samples.classification, lambda p: p["items"].pop()),
    "분류: id 중복": _case(samples.classification, lambda p: p["items"][1].update(id="dog")),
    # matching
    "같은 것 찾기: 정답 인덱스 범위 초과": _case(
        samples.matching, lambda p: p.update(answer_index=3)
    ),
    "같은 것 찾기: 난이도와 보기 수 불일치": _case(samples.matching, lambda p: p["choices"].pop()),
    "같은 것 찾기: 보기 이름 중복": _case(
        samples.matching, lambda p: p["choices"][0].update(label="버스")
    ),
    "같은 것 찾기: 이모지 칸에 문구": _case(
        samples.matching, lambda p: p["target"].update(emoji="뽀로로")
    ),
    # ordering
    "순서: 인덱스 중복": _case(samples.ordering, lambda p: p.update(answer_order=[0, 0, 1])),
    "순서: 인덱스 누락": _case(samples.ordering, lambda p: p.update(answer_order=[0, 1])),
    "순서: 항목 수 초과": _case(
        samples.ordering,
        lambda p: p.update(
            items=[*p["items"], {"id": "dry", "label": "닦기"}], answer_order=[2, 1, 0, 3]
        ),
    ),
    # sizing
    "크기: 정답이 크기와 불일치": _case(
        samples.sizing, lambda p: p.update(answer_order=[0, 1, 2])
    ),
    "크기: 방향과 불일치": _case(samples.sizing, lambda p: p.update(direction="descending")),
    "크기: 같은 크기": _case(samples.sizing, lambda p: p["items"][0].update(relative_size=1)),
    "크기: 범위 밖 크기": _case(samples.sizing, lambda p: p["items"][0].update(relative_size=6)),
    # pairing
    "짝짓기: 중복 짝": _case(samples.pairing, lambda p: p.update(answer_indices=[1, 1])),
    "짝짓기: 범위 밖 짝": _case(samples.pairing, lambda p: p.update(answer_indices=[0, 2])),
    "짝짓기: 좌우 수 불일치": _case(samples.pairing, lambda p: p["right_items"].pop()),
    "짝짓기: 좌우 id 겹침": _case(
        samples.pairing, lambda p: p["right_items"][0].update(id="rabbit")
    ),
}


@pytest.mark.parametrize("payload", INVALID_CASES.values(), ids=INVALID_CASES.keys())
def test_invalid_toy(payload: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        validate(payload)


def test_descending_sizing() -> None:
    payload = {**samples.sizing(), "direction": "descending", "answer_order": [0, 2, 1]}

    assert validate(payload).answer_order == [0, 2, 1]


@pytest.mark.parametrize("term", ["진단", "판정", "치료", "장애 정도", "처방", "완치"])
def test_forbidden_term_in_nested_label(term: str) -> None:
    payload = samples.classification()
    payload["items"][0]["label"] = f"{term} 카드"

    with pytest.raises(ValidationError, match="비진단 원칙"):
        validate(payload)


def test_commercial_character_is_replaced() -> None:
    payload = samples.classification()
    payload["items"][0]["label"] = "티니핑"

    assert validate(payload).items[0].label == "알록달록 과일"


def test_length_limit_applies_after_replacement() -> None:
    payload = samples.classification()
    # 원문은 20자 이하지만 치환하면 20자를 넘습니다.
    payload["items"][0]["label"] = "티니핑" + "가" * 15

    with pytest.raises(ValidationError):
        validate(payload)
