"""고정 5대 교구 템플릿의 JSON 스키마.

`config_json`(DB)과 LLM이 생성한 교구 JSON은 모두 이 스키마를 통과해야 합니다.
정답은 항상 0부터 시작하는 인덱스로 표현합니다.
"""

from enum import StrEnum
from typing import Annotated, ClassVar, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from app.core.guardrails import assert_non_diagnostic, replace_commercial_characters


class TemplateType(StrEnum):
    CLASSIFICATION = "classification"
    MATCHING = "matching"
    ORDERING = "ordering"
    SIZING = "sizing"
    PAIRING = "pairing"


def _safe_text(value: str) -> str:
    """상업 캐릭터를 치환한 뒤 비진단 원칙을 확인합니다."""
    return assert_non_diagnostic(replace_commercial_characters(value).text)


# 길이 제한은 치환이 끝난 문자열에 적용합니다.
Title = Annotated[str, AfterValidator(_safe_text), Field(min_length=1, max_length=40)]
Instruction = Annotated[str, AfterValidator(_safe_text), Field(min_length=1, max_length=100)]
Label = Annotated[str, AfterValidator(_safe_text), Field(min_length=1, max_length=20)]
ElementId = Annotated[str, Field(pattern=r"^[a-z0-9_-]{1,32}$")]
# 글자가 아닌 기호만 허용해 이모지 칸으로 문구가 들어오는 것을 막습니다.
Emoji = Annotated[str, Field(min_length=1, max_length=16, pattern=r"^[^A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ\u1100-\u11ff]+$")]

Difficulty = Annotated[int, Field(ge=1, le=3)]
AnswerIndex = Annotated[int, Field(ge=0)]
CountRange = dict[int, tuple[int, int]]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class ToyItem(_StrictModel):
    id: ElementId
    label: Label
    emoji: Emoji | None = None


class _ToyBase(_StrictModel):
    title: Title
    instruction: Instruction
    difficulty: Difficulty


def _check_count(name: str, count: int, difficulty: int, limits: CountRange) -> None:
    low, high = limits[difficulty]
    if not low <= count <= high:
        expected = f"{low}개" if low == high else f"{low}~{high}개"
        raise ValueError(f"난이도 {difficulty}의 {name} 수는 {expected}여야 합니다 (현재 {count}개)")


def _check_unique(name: str, elements: list) -> None:
    """같은 목록 안에서 id와 표시 이름이 겹치지 않아야 합니다."""
    for attribute in ("id", "label"):
        values = [getattr(element, attribute) for element in elements]
        if len(values) != len(set(values)):
            raise ValueError(f"{name}의 {attribute} 값이 중복됩니다")


def _check_permutation(name: str, indices: list[int], size: int) -> None:
    if sorted(indices) != list(range(size)):
        raise ValueError(f"{name}는 0부터 {size - 1}까지의 인덱스를 한 번씩만 포함해야 합니다")


# ---------------------------------------------------------------------------
# 1. 분류하기: 항목을 알맞은 바구니에 넣기
# ---------------------------------------------------------------------------


class Category(_StrictModel):
    id: ElementId
    label: Label
    emoji: Emoji | None = None


class ClassificationItem(ToyItem):
    answer_index: AnswerIndex


class ClassificationToy(_ToyBase):
    template_type: Literal["classification"]
    categories: list[Category]
    items: list[ClassificationItem]

    CATEGORY_LIMITS: ClassVar[CountRange] = {1: (2, 2), 2: (2, 2), 3: (2, 3)}
    ITEM_LIMITS: ClassVar[CountRange] = {1: (2, 4), 2: (4, 6), 3: (6, 8)}

    @model_validator(mode="after")
    def _validate(self) -> Self:
        _check_count("categories", len(self.categories), self.difficulty, self.CATEGORY_LIMITS)
        _check_count("items", len(self.items), self.difficulty, self.ITEM_LIMITS)
        _check_unique("categories", self.categories)
        _check_unique("items", self.items)
        used = {item.answer_index for item in self.items}
        if max(used) >= len(self.categories):
            raise ValueError("items의 answer_index가 categories 범위를 벗어났습니다")
        if len(used) != len(self.categories):
            raise ValueError("모든 category에는 정답 항목이 1개 이상 있어야 합니다")
        return self


# ---------------------------------------------------------------------------
# 2. 같은 것 찾기: 제시한 항목과 맞는 보기 고르기
# ---------------------------------------------------------------------------


class MatchingToy(_ToyBase):
    template_type: Literal["matching"]
    target: ToyItem
    choices: list[ToyItem]
    answer_index: AnswerIndex

    CHOICE_LIMITS: ClassVar[CountRange] = {1: (2, 2), 2: (3, 3), 3: (4, 4)}

    @model_validator(mode="after")
    def _validate(self) -> Self:
        _check_count("choices", len(self.choices), self.difficulty, self.CHOICE_LIMITS)
        _check_unique("choices", self.choices)
        if self.answer_index >= len(self.choices):
            raise ValueError("answer_index가 choices 범위를 벗어났습니다")
        return self


# ---------------------------------------------------------------------------
# 3. 순서 맞추기: 일의 차례대로 놓기
# ---------------------------------------------------------------------------


class OrderingToy(_ToyBase):
    template_type: Literal["ordering"]
    items: list[ToyItem]
    # 첫 번째 차례부터 items의 인덱스를 나열합니다.
    answer_order: list[AnswerIndex]

    ITEM_LIMITS: ClassVar[CountRange] = {1: (2, 3), 2: (3, 4), 3: (4, 5)}

    @model_validator(mode="after")
    def _validate(self) -> Self:
        _check_count("items", len(self.items), self.difficulty, self.ITEM_LIMITS)
        _check_unique("items", self.items)
        _check_permutation("answer_order", self.answer_order, len(self.items))
        return self


# ---------------------------------------------------------------------------
# 4. 크기 비교: 크기순으로 놓기
# ---------------------------------------------------------------------------


class SizingItem(ToyItem):
    relative_size: Annotated[int, Field(ge=1, le=5)]


class SizingToy(_ToyBase):
    template_type: Literal["sizing"]
    direction: Literal["ascending", "descending"]
    items: list[SizingItem]
    answer_order: list[AnswerIndex]

    ITEM_LIMITS: ClassVar[CountRange] = {1: (2, 2), 2: (3, 3), 3: (4, 5)}

    @model_validator(mode="after")
    def _validate(self) -> Self:
        _check_count("items", len(self.items), self.difficulty, self.ITEM_LIMITS)
        _check_unique("items", self.items)
        sizes = [item.relative_size for item in self.items]
        if len(sizes) != len(set(sizes)):
            raise ValueError("relative_size 값은 서로 달라야 합니다")
        _check_permutation("answer_order", self.answer_order, len(self.items))
        expected = sorted(
            range(len(sizes)), key=sizes.__getitem__, reverse=self.direction == "descending"
        )
        if self.answer_order != expected:
            raise ValueError("answer_order가 relative_size와 direction에 맞지 않습니다")
        return self


# ---------------------------------------------------------------------------
# 5. 짝짓기: 왼쪽과 오른쪽을 1:1로 연결하기
# ---------------------------------------------------------------------------


class PairingToy(_ToyBase):
    template_type: Literal["pairing"]
    left_items: list[ToyItem]
    right_items: list[ToyItem]
    # left_items[i]의 짝은 right_items[answer_indices[i]]입니다.
    answer_indices: list[AnswerIndex]

    PAIR_LIMITS: ClassVar[CountRange] = {1: (2, 2), 2: (3, 3), 3: (4, 5)}

    @model_validator(mode="after")
    def _validate(self) -> Self:
        _check_count("left_items", len(self.left_items), self.difficulty, self.PAIR_LIMITS)
        if len(self.left_items) != len(self.right_items):
            raise ValueError("left_items와 right_items의 수가 같아야 합니다")
        _check_unique("left_items", self.left_items)
        _check_unique("right_items", self.right_items)
        ids = [item.id for item in (*self.left_items, *self.right_items)]
        if len(ids) != len(set(ids)):
            raise ValueError("left_items와 right_items의 id가 서로 겹칩니다")
        _check_permutation("answer_indices", self.answer_indices, len(self.left_items))
        return self


ToyConfig = Annotated[
    ClassificationToy | MatchingToy | OrderingToy | SizingToy | PairingToy,
    Field(discriminator="template_type"),
]

toy_config_adapter: TypeAdapter[ToyConfig] = TypeAdapter(ToyConfig)


class ToyValidationResponse(BaseModel):
    valid: Literal[True] = True
    template_type: TemplateType
    difficulty: int
    # 상업 캐릭터 치환까지 끝난 설정. 저장 · 표시에는 이 값을 사용합니다.
    config: ToyConfig
    substituted_keywords: list[str]
