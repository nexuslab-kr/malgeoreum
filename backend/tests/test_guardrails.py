from datetime import date, datetime, timedelta

import pytest

from app.core.guardrails import (
    FORBIDDEN_TERMS,
    KST,
    ConsentError,
    NonDiagnosticViolation,
    assert_non_diagnostic,
    calculate_age,
    find_commercial_characters,
    find_forbidden_terms,
    mask_pii,
    replace_commercial_characters,
    verify_child_consent,
)

# ---------------------------------------------------------------------------
# 비진단 원칙
# ---------------------------------------------------------------------------


def test_forbidden_terms_are_the_agreed_six() -> None:
    assert FORBIDDEN_TERMS == ("진단", "판정", "치료", "장애 정도", "처방", "완치")


@pytest.mark.parametrize(
    ("text", "term"),
    [
        ("언어 발달을 진단합니다", "진단"),
        ("지연으로 판정됩니다", "판정"),
        ("언어치료가 필요해요", "치료"),
        ("장애 정도를 알려드려요", "장애 정도"),
        ("장애정도", "장애 정도"),
        ("장애\n정도", "장애 정도"),
        ("맞춤 처방", "처방"),
        ("곧 완치돼요", "완치"),
        ("진\u200b단", "진단"),
        ("**진**단", "진단"),
        ("치·료", "치료"),
        ("\u110c\u1175\u11ab\u1103\u1161\u11ab", "진단"),
    ],
)
def test_forbidden_term_detected(text: str, term: str) -> None:
    assert find_forbidden_terms(text) == [term]
    with pytest.raises(NonDiagnosticViolation) as error:
        assert_non_diagnostic(text)
    assert error.value.terms == [term]


@pytest.mark.parametrize(
    "text",
    ["오늘은 과일 놀이를 했어요", "사진 단어 카드", "장애물 넘기", "참고 자료로 활용해 주세요"],
)
def test_allowed_text(text: str) -> None:
    assert assert_non_diagnostic(text) == text


# ---------------------------------------------------------------------------
# PII 마스킹
# ---------------------------------------------------------------------------


def test_mask_known_child_names() -> None:
    result = mask_pii("김민준이가 서연이랑 놀았어요. 민준이는 즐거워했어요.", ["김민준", "이서연"])

    assert result.text == "[아동A]이가 [아동B]이랑 놀았어요. [아동A]이는 즐거워했어요."
    assert result.counts == {"child_name": 3}


@pytest.mark.parametrize(
    "text",
    [
        "아동명: 홍길동",
        "이름 : 홍길동",
        "아이 이름은 홍길동이에요",
        "자녀 이름은 홍길동입니다. 홍길동은 다섯 살이에요",
    ],
)
def test_mask_labeled_name(text: str) -> None:
    masked = mask_pii(text).text

    assert "홍길동" not in masked
    assert "[아동A]" in masked


@pytest.mark.parametrize(
    "value",
    [
        "010-1234-5678",
        "01012345678",
        "010 1234 5678",
        "010.1234.5678",
        "+82 10-1234-5678",
        "02-123-4567",
        "(031) 123-4567",
        "070-1234-5678",
        "０１０－１２３４－５６７８",
    ],
)
def test_mask_phone(value: str) -> None:
    assert mask_pii(f"연락처는 {value} 입니다").text == "연락처는 [전화번호] 입니다"


@pytest.mark.parametrize(
    "value",
    [
        "2021-03-15",
        "2021.3.15",
        "2021/03/15",
        "2021년 3월 15일",
        "21년 3월 15일생",
        "210315생",
    ],
)
def test_mask_birth_date(value: str) -> None:
    assert mask_pii(f"아이는 {value} 이에요").text == "아이는 [생년월일] 이에요"


def test_mask_labeled_compact_birth_date() -> None:
    assert mask_pii("생년월일: 210315").text == "생년월일: [생년월일]"


@pytest.mark.parametrize(
    "value",
    [
        "서울특별시 강남구 테헤란로 123",
        "서울 강남구 테헤란로 123",
        "경기도 성남시 분당구 불정로 6",
        "성남시 분당구 정자동 178-1",
        "마포구 월드컵북로 396, 101동 1001호",
        "서울시 강남구",
        "테헤란로 4길 15 101호",
        "판교역로 235번길 10",
        "역삼동 123번지",
        "101동 1001호",
    ],
)
def test_mask_address(value: str) -> None:
    masked = mask_pii(f"우리 집은 {value} 근처예요").text

    assert masked == "우리 집은 [주소] 근처예요"


def test_mask_other_identifiers() -> None:
    masked = mask_pii("parent@example.com / 210315-3123456").text

    assert masked == "[이메일] / [주민번호]"


@pytest.mark.parametrize(
    "text",
    [
        "오늘 놀이를 3번 했고 정답은 5개예요",
        "그대로 2번 더 해 봤어요",
        "친구와 추가로 3회 놀이",
        "집중 시간은 120초였어요",
        "과일 이름은 사과예요",
    ],
)
def test_mask_keeps_ordinary_text(text: str) -> None:
    result = mask_pii(text)

    assert result.text == text
    assert result.counts == {}


def test_mask_is_idempotent() -> None:
    once = mask_pii("아동명: 홍길동, 010-1234-5678, 2021-03-15").text

    assert mask_pii(once).text == once


# ---------------------------------------------------------------------------
# 상업 캐릭터 치환
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("뽀로로를 찾아요", "아기 공룡을 찾아요"),
        ("뽀로로가 좋아", "아기 공룡이 좋아"),
        ("티니핑과 놀기", "알록달록 과일과 놀기"),
        ("타요버스 색칠", "파란 자동차 색칠"),
        ("아기상어 노래", "작은 물고기 노래"),
        ("Pororo puzzle", "아기 공룡 puzzle"),
        ("캐치티니핑 카드", "알록달록 과일 카드"),
        ("포켓몬으로 놀자", "숲속 동물로 놀자"),
        ("헬로카봇 출동", "빨간 자동차 출동"),
    ],
)
def test_replace_commercial_characters(text: str, expected: str) -> None:
    assert replace_commercial_characters(text).text == expected


@pytest.mark.parametrize(
    "text",
    ["버스를 타요", "트램펄린에서 폴짝", "바비큐 파티", "공룡 자동차 과일", "photayoga"],
)
def test_keeps_ordinary_words(text: str) -> None:
    result = replace_commercial_characters(text)

    assert result.text == text
    assert result.replaced == []


def test_replacement_preserves_emoji_and_punctuation() -> None:
    text = "가족 \U0001f468\u200d\U0001f469\u200d\U0001f467 놀이…"

    assert replace_commercial_characters(text).text == text


def test_find_commercial_characters_in_nested_data() -> None:
    data = {"title": "뽀로로", "items": [{"label": "하츄핑"}, {"label": "뽀로로"}]}

    assert find_commercial_characters(data) == ["뽀로로", "하츄핑"]


# ---------------------------------------------------------------------------
# 동의 검증
# ---------------------------------------------------------------------------

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=KST)
CONSENTED = NOW - timedelta(days=1)
UNDER_14 = date(2020, 5, 1)
OVER_14 = date(2010, 5, 1)


@pytest.mark.parametrize(
    ("birth_date", "expected"),
    [(date(2012, 11, 30), 14), (date(2012, 12, 1), 13), (date(2020, 1, 1), 6)],
)
def test_calculate_age(birth_date: date, expected: int) -> None:
    assert calculate_age(birth_date, NOW.date()) == expected


def test_consent_complete() -> None:
    verify_child_consent(
        birth_date=UNDER_14,
        consent_guardian_at=CONSENTED,
        consent_sensitive_at=CONSENTED,
        now=NOW,
    )


@pytest.mark.parametrize(
    ("birth_date", "guardian", "sensitive", "fields"),
    [
        (UNDER_14, None, CONSENTED, ["consent_guardian_at"]),
        (UNDER_14, CONSENTED, None, ["consent_sensitive_at"]),
        (UNDER_14, None, None, ["consent_guardian_at", "consent_sensitive_at"]),
        # 생년월일을 모르면 만 14세 미만으로 봅니다.
        (None, None, CONSENTED, ["consent_guardian_at"]),
        # 14번째 생일 전날
        (date(2012, 12, 1), None, CONSENTED, ["consent_guardian_at"]),
        (OVER_14, None, None, ["consent_sensitive_at"]),
        (UNDER_14, NOW + timedelta(minutes=1), CONSENTED, ["consent_guardian_at"]),
        (UNDER_14, CONSENTED, datetime(2026, 11, 1), ["consent_sensitive_at"]),
    ],
)
def test_consent_missing_or_invalid(birth_date, guardian, sensitive, fields) -> None:
    with pytest.raises(ConsentError) as error:
        verify_child_consent(
            birth_date=birth_date,
            consent_guardian_at=guardian,
            consent_sensitive_at=sensitive,
            now=NOW,
        )

    assert error.value.fields == fields


def test_guardian_consent_not_required_from_14() -> None:
    verify_child_consent(
        birth_date=date(2012, 11, 30),
        consent_guardian_at=None,
        consent_sensitive_at=CONSENTED,
        now=NOW,
    )


def test_future_birth_date_is_rejected() -> None:
    with pytest.raises(ValueError):
        verify_child_consent(
            birth_date=date(2030, 1, 1),
            consent_guardian_at=CONSENTED,
            consent_sensitive_at=CONSENTED,
            now=NOW,
        )
