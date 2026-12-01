from typing import Any

import pytest
import samples
from pydantic import ValidationError

from app.schemas.touch_log import SessionTouchLogUploadRequest, TouchLog


def test_valid_upload() -> None:
    upload = SessionTouchLogUploadRequest.model_validate(samples.session_upload(ended_at=None))

    assert len(upload.logs) == 2


def test_untouched_log() -> None:
    log = TouchLog.model_validate(
        samples.touch_log(
            first_touch_ms=None, wrong_attempts=0, wrong_pattern_json=[], is_correct=False
        )
    )

    assert log.first_touch_ms is None


@pytest.mark.parametrize(
    "changes",
    [
        {"first_touch_ms": -1},
        {"first_touch_ms": "100"},
        {"first_touch_ms": None},
        {"hesitation_count": -1},
        {"wrong_attempts": 0},
        {"hint_level": 4},
        {"focus_duration_sec": -0.1},
        {"is_correct": "true"},
        {"wrong_pattern_json": [{"selected_index": 0}]},
        {"audio_url": "https://example.invalid/a.mp3"},
        {"camera_frame": "base64"},
    ],
)
def test_invalid_log(changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        TouchLog.model_validate(samples.touch_log(**changes))


@pytest.mark.parametrize(
    "changes",
    [
        {"logs": []},
        {"logs": [samples.touch_log(sequence_no=n) for n in range(201)]},
        {"logs": [samples.touch_log(), samples.touch_log()]},
        {"sound_env_mode": "loud"},
        {"started_at": "2026-11-30T10:00:00"},
        {"ended_at": "2026-11-30T09:00:00+09:00"},
        {"child_name": "김민준"},
    ],
)
def test_invalid_upload(changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        SessionTouchLogUploadRequest.model_validate(samples.session_upload(**changes))
