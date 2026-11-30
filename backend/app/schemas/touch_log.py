"""미세 터치 로그와 세션 일괄 업로드 스키마.

카메라 · 녹음 데이터는 수집하지 않습니다. 정의되지 않은 필드는 모두 거부합니다.
"""

from enum import StrEnum
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

MAX_LOGS_PER_UPLOAD = 200

Count = Annotated[int, Field(strict=True, ge=0, le=1000)]
Index = Annotated[int, Field(strict=True, ge=0, le=100)]
Milliseconds = Annotated[int, Field(strict=True, ge=0, le=3_600_000)]


class SoundEnvMode(StrEnum):
    """놀이할 때의 소리 설정."""

    SILENT = "silent"
    LOW = "low"
    NORMAL = "normal"


class _RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WrongAttempt(_RequestModel):
    """틀린 선택 한 번. 좌표나 화면 녹화 없이 인덱스와 시각만 남깁니다."""

    selected_index: Index
    expected_index: Index
    elapsed_ms: Milliseconds


class TouchLog(_RequestModel):
    toy_id: UUID
    # 세션 안에서의 기록 순번
    sequence_no: Annotated[int, Field(strict=True, ge=0, le=10_000)]
    # 한 번도 터치하지 않았으면 null
    first_touch_ms: Milliseconds | None
    hesitation_count: Count
    wrong_attempts: Count
    wrong_pattern_json: Annotated[list[WrongAttempt], Field(max_length=50)] = Field(
        default_factory=list
    )
    hint_level: Annotated[int, Field(strict=True, ge=0, le=3)]
    focus_duration_sec: Annotated[float, Field(strict=True, ge=0, le=3600)]
    is_correct: Annotated[bool, Field(strict=True)]

    @model_validator(mode="after")
    def _validate(self) -> Self:
        if len(self.wrong_pattern_json) > self.wrong_attempts:
            raise ValueError("wrong_pattern_json 항목 수가 wrong_attempts보다 많습니다")
        if self.first_touch_ms is None and (self.is_correct or self.wrong_attempts):
            raise ValueError("터치가 없으면 정답이나 오답 기록이 있을 수 없습니다")
        return self


class SessionTouchLogUploadRequest(_RequestModel):
    session_id: UUID
    child_id: UUID
    sound_env_mode: SoundEnvMode
    started_at: AwareDatetime
    ended_at: AwareDatetime | None = None
    logs: Annotated[list[TouchLog], Field(min_length=1, max_length=MAX_LOGS_PER_UPLOAD)]

    @model_validator(mode="after")
    def _validate(self) -> Self:
        if self.ended_at is not None and self.ended_at < self.started_at:
            raise ValueError("ended_at은 started_at보다 빠를 수 없습니다")
        sequence_numbers = [log.sequence_no for log in self.logs]
        if len(sequence_numbers) != len(set(sequence_numbers)):
            raise ValueError("sequence_no가 중복됩니다")
        return self


class SessionTouchLogUploadResponse(BaseModel):
    # 검증만 수행하며 저장하지 않습니다.
    status: Literal["validated"] = "validated"
    session_id: UUID
    accepted_count: int
    correct_count: int
