"""도메인 · 보안 가드레일.

1. 비진단 원칙: 금지어가 포함된 출력을 차단합니다.
2. PII 마스킹: 외부 AI 호출 전에 아동 식별 정보를 치환합니다.
3. 상업 캐릭터 치환: 상업 IP 키워드를 일반 소재로 바꿉니다.
4. 동의 검증: 법정대리인 동의와 민감정보 별도 동의를 확인합니다.

규칙 기반 필터이므로 모든 표현을 잡아내지는 못합니다. 한계는 각 함수 설명에 적었습니다.
"""

import re
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any


# 단어 중간에 넣어도 보이지 않는 문자: 폭 없는 공백, 단어 결합자, BOM, 소프트 하이픈
_INVISIBLE = dict.fromkeys((0x200B, 0x2060, 0xFEFF, 0x00AD))


def _normalize(text: str) -> str:
    """전각 문자 · 분리된 자모를 합치고, 보이지 않는 서식 문자를 제거합니다."""
    normalized = unicodedata.normalize("NFKC", text)
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Cf")


def _clean_for_output(text: str) -> str:
    """저장 · 표시할 문자열용 정리. 결합 이모지(ZWJ)와 문장 부호 모양은 보존합니다."""
    return unicodedata.normalize("NFC", text).translate(_INVISIBLE)


def iter_strings(value: Any) -> Iterator[str]:
    """dict · list 안의 모든 문자열(키 포함)을 순회합니다."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from iter_strings(key)
            yield from iter_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from iter_strings(item)


# ---------------------------------------------------------------------------
# 1. 비진단 원칙
# ---------------------------------------------------------------------------

FORBIDDEN_TERMS: tuple[str, ...] = ("진단", "판정", "치료", "장애 정도", "처방", "완치")

# 글자 사이에 끼워 넣어 필터를 피하는 기호. 공백은 "사진 단어" 같은 오탐 때문에 제외합니다.
_TERM_SEPARATOR = r"[·ㆍ*_~`]*"


def _term_pattern(term: str) -> re.Pattern[str]:
    words = [_TERM_SEPARATOR.join(map(re.escape, _normalize(word))) for word in term.split()]
    # 여러 단어로 된 금지어("장애 정도")는 단어 사이 공백 유무와 무관하게 찾습니다.
    return re.compile(r"[\s·ㆍ*_~`]*".join(words))


_FORBIDDEN_PATTERNS = {term: _term_pattern(term) for term in FORBIDDEN_TERMS}


class NonDiagnosticViolation(ValueError):
    """비진단 원칙에 어긋나는 표현이 있을 때 발생합니다."""

    def __init__(self, terms: list[str]) -> None:
        self.terms = terms
        super().__init__(f"비진단 원칙 위반 표현이 포함되어 있습니다: {', '.join(terms)}")


def find_forbidden_terms(text: str) -> list[str]:
    """포함된 금지어 목록을 반환합니다.

    부분 문자열로 검사하므로 "치료실"처럼 금지어를 포함한 단어도 차단합니다.
    """
    normalized = _normalize(text)
    return [term for term, pattern in _FORBIDDEN_PATTERNS.items() if pattern.search(normalized)]


def assert_non_diagnostic(text: str) -> str:
    """금지어가 없으면 원문을 그대로 반환하고, 있으면 예외를 발생시킵니다."""
    terms = find_forbidden_terms(text)
    if terms:
        raise NonDiagnosticViolation(terms)
    return text


# ---------------------------------------------------------------------------
# 2. PII 마스킹
# ---------------------------------------------------------------------------

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

_RESIDENT_ID = re.compile(r"(?<!\d)\d{6}\s?-\s?[1-8]\d{6}(?!\d)|(?<!\d)\d{6}[1-8]\d{6}(?!\d)")

_PHONE = re.compile(
    r"(?<![\d-])"
    r"(?:\+82[-.\s]?0?|\(?0)"
    r"(?:1[016789]|2|[3-6][1-5]|70|50\d?)"
    r"\)?[-.\s]{0,3}\d{3,4}[-.\s]{0,3}\d{4}"
    r"(?!\d)"
)

_MONTH = r"(?:1[0-2]|0?[1-9])"
_DAY = r"(?:3[01]|[12]\d|0?[1-9])"
_BIRTH_DATE_PATTERNS = (
    re.compile(rf"(?<!\d)(?:19|20)\d{{2}}\s?[-./]\s?{_MONTH}\s?[-./]\s?{_DAY}(?!\d)\.?"),
    re.compile(rf"(?<!\d)(?:(?:19|20)?\d{{2}})\s?년\s?{_MONTH}\s?월\s?{_DAY}\s?일(?:생)?"),
    re.compile(r"(?<=생년월일)(?P<lead>\s*(?:은|는|:)?\s*)(?:\d{8}|\d{6})(?!\d)"),
    re.compile(r"(?<!\d)\d{6}(?:\d{2})?\s?생(?![가-힣])"),
)

_PROVINCE_SHORT = (
    r"(?:서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주)"
)
_PROVINCE_FULL = (
    r"(?:(?:서울|부산|대구|인천|광주|대전|울산)(?:특별시|광역시|시)"
    r"|세종(?:특별자치시|시)"
    r"|(?:경기|강원|제주)(?:특별자치도|도)"
    r"|(?:충청[남북]|전라[남북]|경상[남북]|전북특별자치)도)"
)
_DISTRICT = r"(?:[가-힣]{1,6}(?:시|군|구)\s+)"
_TOWN = r"(?:[가-힣0-9]{1,8}(?:읍|면|동|리|가)\s+)"
# 번호 뒤에 횟수 · 수량 단위가 오면 주소가 아닙니다. ("추가로 2번")
_NOT_COUNTER = r"(?!\d|\s?(?:번(?!길|지)|회|개|초|분|살|세|점|장|명|단계|%))"
_ROAD = rf"[가-힣0-9]{{1,12}}(?:대로|로|길)\s?(?:\d{{1,4}}번?길\s?)?\d{{1,5}}(?:-\d{{1,5}})?{_NOT_COUNTER}"
_LOT = rf"[가-힣0-9]{{1,8}}(?:동|리|가)\s?\d{{1,5}}(?:-\d{{1,5}})?(?:\s?번지|{_NOT_COUNTER})"
_UNIT = r"(?:,?\s*(?:[가-힣A-Za-z0-9]{1,15}(?:아파트|빌라|빌딩|타운|맨션)\s*)?(?:\d{1,4}\s?동\s*)?\d{1,4}\s?(?:호|층))"

_ADDRESS_PATTERNS = (
    # 라벨이 붙은 주소는 줄 끝까지 가립니다.
    re.compile(r"(?P<lead>(?:주소|거주지|사는\s?곳)\s*[:：]\s*)[^\n]+"),
    # 시 · 군 · 구 + 도로명 또는 지번
    re.compile(
        rf"(?:(?:{_PROVINCE_FULL}|{_PROVINCE_SHORT})\s+)?{_DISTRICT}{{1,3}}{_TOWN}?"
        rf"(?:{_ROAD}|{_LOT})(?:\s?번지)?{_UNIT}?"
    ),
    # 정식 광역 지명 + 시 · 군 · 구
    re.compile(rf"{_PROVINCE_FULL}(?:\s+[가-힣]{{1,6}}(?:시|군|구)(?![가-힣]))+(?:\s+[가-힣0-9]{{1,8}}(?:읍|면|동)(?![가-힣]))?"),
    # 지역명 없이 쓴 "○○로 4길 15", "○○로 235번길 10"
    re.compile(
        rf"[가-힣0-9]{{1,12}}로\s?\d{{1,4}}번?길\s?\d{{1,5}}(?:-\d{{1,5}})?{_NOT_COUNTER}{_UNIT}?"
    ),
    # 지역명 없이 쓴 대로 · 번길 · 번지 주소
    re.compile(rf"[가-힣0-9]{{1,12}}(?:대로|번길)\s?\d{{1,5}}(?:-\d{{1,5}})?{_NOT_COUNTER}{_UNIT}?"),
    re.compile(rf"[가-힣]{{1,8}}(?:동|리|가)\s?\d{{1,5}}(?:-\d{{1,5}})?\s?번지{_UNIT}?"),
    re.compile(rf"[가-힣]{{2,12}}(?:로|길)\s?\d{{1,5}}(?:-\d{{1,5}})?{_UNIT}"),
    # 동 · 호수
    re.compile(r"(?<!\d)\d{1,4}\s?동\s?\d{1,4}\s?호"),
)

_NAME_PATTERNS = (
    # "아동명: 홍길동", "이름: 홍길동"
    re.compile(
        r"(?:(?:아동|아이|자녀)\s?(?:이름|성명|명)|이름|성명)\s*[:：]\s*(?P<name>[가-힣]{2,4})(?![가-힣])"
    ),
    # "아이 이름은 홍길동이에요"
    re.compile(
        r"(?:아동|아이|자녀)(?:의)?\s?이름은\s*(?P<name>[가-힣]{2,4}?)"
        r"(?=이에요|예요|입니다|이야|야|이고|이며|인데|[^가-힣]|$)"
    ),
)


@dataclass(frozen=True)
class MaskResult:
    text: str
    counts: dict[str, int]


def _child_label(index: int) -> str:
    suffix = chr(ord("A") + index) if index < 26 else str(index + 1)
    return f"[아동{suffix}]"


def _name_variants(name: str) -> list[str]:
    """성과 이름을 함께 받으면 이름만 부른 표현도 가립니다."""
    variants = [name]
    if re.fullmatch(r"[가-힣]{3,4}", name):
        variants.append(name[1:])
    return variants


def find_labeled_names(text: str) -> list[str]:
    """ "이름: ...", "아이 이름은 ..." 처럼 라벨이 붙은 이름을 찾습니다."""
    normalized = _normalize(text)
    return [
        match.group("name")
        for pattern in _NAME_PATTERNS
        for match in pattern.finditer(normalized)
    ]


def mask_pii(text: str, child_names: Iterable[str] = ()) -> MaskResult:
    """아동 이름 · 생년월일 · 전화번호 · 주소(와 이메일 · 주민번호)를 치환합니다.

    이름은 문장만으로 알아낼 수 없으므로 호출자가 `child_names`로 넘겨야 합니다.
    넘기지 않으면 "아이 이름은 ...", "이름: ..." 처럼 라벨이 있는 이름만 가립니다.
    """
    result = _normalize(text)
    counts: dict[str, int] = {}

    def replace(pattern: re.Pattern[str], placeholder: str, kind: str) -> None:
        nonlocal result

        def substitute(match: re.Match[str]) -> str:
            lead = match.groupdict().get("lead") or ""
            return f"{lead}{placeholder}"

        result, count = pattern.subn(substitute, result)
        if count:
            counts[kind] = counts.get(kind, 0) + count

    replace(_EMAIL, "[이메일]", "email")
    replace(_RESIDENT_ID, "[주민번호]", "resident_id")
    replace(_PHONE, "[전화번호]", "phone")
    for pattern in _BIRTH_DATE_PATTERNS:
        replace(pattern, "[생년월일]", "birth_date")
    for pattern in _ADDRESS_PATTERNS:
        replace(pattern, "[주소]", "address")

    names = [_normalize(name).strip() for name in child_names]
    names.extend(find_labeled_names(result))

    # 같은 아동의 전체 이름과 이름만 있는 표현은 같은 기호를 씁니다.
    labels: dict[str, str] = {}
    child_count = 0
    for name in sorted(dict.fromkeys(filter(None, names)), key=len, reverse=True):
        if name in labels:
            continue
        label = _child_label(child_count)
        child_count += 1
        for variant in _name_variants(name):
            labels.setdefault(variant, label)

    if labels:
        name_pattern = re.compile(
            "|".join(re.escape(name) for name in sorted(labels, key=len, reverse=True))
        )
        result, count = name_pattern.subn(lambda match: labels[match.group(0)], result)
        if count:
            counts["child_name"] = count

    return MaskResult(text=result, counts=counts)


# ---------------------------------------------------------------------------
# 3. 상업 캐릭터 치환
# ---------------------------------------------------------------------------

# 키워드의 공백은 있어도 없어도 일치합니다.
# 일상어와 겹치는 단어(타요, 폴리, 마리오, 바비 등)는 작품명 전체로만 등록합니다.
COMMERCIAL_CHARACTERS: dict[str, str] = {
    "뽀롱뽀롱 뽀로로": "아기 공룡",
    "뽀로로": "아기 공룡",
    "pororo": "아기 공룡",
    "크롱": "초록 공룡",
    "캐치 티니핑": "알록달록 과일",
    "티니핑": "알록달록 과일",
    "teenieping": "알록달록 과일",
    "하츄핑": "분홍 복숭아",
    "꼬마버스 타요": "파란 자동차",
    "타요 버스": "파란 자동차",
    "tayo": "파란 자동차",
    "로보카 폴리": "경찰 자동차",
    "헬로 카봇": "빨간 자동차",
    "카봇": "빨간 자동차",
    "또봇": "노란 자동차",
    "아기 상어": "작은 물고기",
    "상어 가족": "물고기 가족",
    "핑크퐁": "분홍 여우",
    "pinkfong": "분홍 여우",
    "포켓몬스터": "숲속 동물",
    "포켓몬": "숲속 동물",
    "pokemon": "숲속 동물",
    "피카츄": "노란 병아리",
    "pikachu": "노란 병아리",
    "헬로키티": "흰 고양이",
    "쿠로미": "검은 고양이",
    "마이 멜로디": "아기 토끼",
    "시나모롤": "흰 강아지",
    "산리오": "동물 친구",
    "미키 마우스": "작은 생쥐",
    "겨울왕국": "눈 나라",
    "디즈니": "동화 나라",
    "엘사": "눈송이",
    "슈퍼 마리오": "자동차 운전사",
    "도라에몽": "파란 고양이",
    "짱구는 못말려": "씩씩한 어린이",
    "시크릿 쥬쥬": "예쁜 꽃",
    "콩순이": "인형 친구",
    "옥토넛": "바다 동물",
    "슈퍼윙스": "작은 비행기",
    "브레드 이발소": "빵 가게",
    "신비아파트": "우리 동네",
    "베이블레이드": "팽이",
    "바비 인형": "인형",
    "레고": "블록",
}


def _compact(keyword: str) -> str:
    return re.sub(r"\s", "", keyword).casefold()


def _keyword_regex(keyword: str) -> str:
    body = r"\s*".join(map(re.escape, keyword.replace(" ", "")))
    if keyword.isascii():
        return rf"(?<![A-Za-z]){body}(?![A-Za-z])"
    return body


_CHARACTER_LOOKUP = {_compact(key): (key, value) for key, value in COMMERCIAL_CHARACTERS.items()}
_CHARACTER_PATTERN = re.compile(
    "(?P<keyword>"
    + "|".join(_keyword_regex(key) for key in sorted(COMMERCIAL_CHARACTERS, key=lambda k: -len(_compact(k))))
    + ")"
    # 치환한 단어에 맞게 고칠 조사. 뒤에 다른 글자가 이어지면 조사로 보지 않습니다.
    + r"(?P<josa>(?:이랑|랑|이에요|예요|으로|로|을|를|은|는|이|가|과|와)(?![가-힣]))?",
    re.IGNORECASE,
)

# (받침 있음, 받침 없음)
_JOSA_PAIRS = (("이랑", "랑"), ("이에요", "예요"), ("으로", "로"), ("을", "를"), ("은", "는"), ("이", "가"), ("과", "와"))


def _fix_josa(word: str, josa: str) -> str:
    last = word[-1]
    if not "가" <= last <= "힣":
        return josa
    final = (ord(last) - ord("가")) % 28
    for with_final, without_final in _JOSA_PAIRS:
        if josa in (with_final, without_final):
            # "ㄹ" 받침 뒤에는 "로"를 씁니다.
            if with_final == "으로" and final == 8:
                return without_final
            return with_final if final else without_final
    return josa


@dataclass(frozen=True)
class SubstitutionResult:
    text: str
    replaced: list[str]


def replace_commercial_characters(text: str) -> SubstitutionResult:
    """등록된 상업 캐릭터 키워드를 일반 소재로 바꿉니다. 등록되지 않은 IP는 통과합니다."""
    replaced: list[str] = []

    def substitute(match: re.Match[str]) -> str:
        keyword, replacement = _CHARACTER_LOOKUP[_compact(match.group("keyword"))]
        replaced.append(keyword)
        josa = match.group("josa")
        return replacement + (_fix_josa(replacement, josa) if josa else "")

    result = _CHARACTER_PATTERN.sub(substitute, _clean_for_output(text))
    return SubstitutionResult(text=result, replaced=replaced)


def find_commercial_characters(value: Any) -> list[str]:
    """문자열 · dict · list에서 발견한 상업 캐릭터 키워드를 중복 없이 반환합니다."""
    found: dict[str, None] = {}
    for text in iter_strings(value):
        found.update(dict.fromkeys(replace_commercial_characters(text).replaced))
    return list(found)


# ---------------------------------------------------------------------------
# 4. 동의 검증
# ---------------------------------------------------------------------------

GUARDIAN_CONSENT_AGE = 14
KST = timezone(timedelta(hours=9))


class ConsentError(ValueError):
    """필수 동의가 없거나 유효하지 않을 때 발생합니다."""

    def __init__(self, fields: list[str]) -> None:
        self.fields = fields
        super().__init__(f"필수 동의가 없거나 유효하지 않습니다: {', '.join(fields)}")


def calculate_age(birth_date: date, today: date) -> int:
    """만 나이를 계산합니다."""
    if birth_date > today:
        raise ValueError("생년월일이 오늘보다 뒤일 수 없습니다")
    before_birthday = (today.month, today.day) < (birth_date.month, birth_date.day)
    return today.year - birth_date.year - int(before_birthday)


def verify_child_consent(
    *,
    consent_guardian_at: datetime | None,
    consent_sensitive_at: datetime | None,
    birth_date: date | None = None,
    now: datetime | None = None,
) -> None:
    """아동 정보를 처리하기 전에 호출합니다. 문제가 있으면 `ConsentError`를 발생시킵니다.

    - 만 14세 미만이면 법정대리인 동의가 필수입니다. 생년월일을 모르면 만 14세 미만으로 봅니다.
    - 민감정보 별도 동의는 나이와 관계없이 필수입니다.
    - 동의 시각은 시간대 정보가 있어야 하고 현재보다 뒤일 수 없습니다.
    """
    current = now or datetime.now(KST)
    needs_guardian = (
        birth_date is None
        or calculate_age(birth_date, current.astimezone(KST).date()) < GUARDIAN_CONSENT_AGE
    )

    def is_valid(value: datetime | None) -> bool:
        return value is not None and value.utcoffset() is not None and value <= current

    invalid: list[str] = []
    if needs_guardian and not is_valid(consent_guardian_at):
        invalid.append("consent_guardian_at")
    if not is_valid(consent_sensitive_at):
        invalid.append("consent_sensitive_at")
    if invalid:
        raise ConsentError(invalid)
