import pytest
import samples
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_health(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "app_env": "test", "llm_mode": "dry_run"}


@pytest.mark.parametrize(
    ("app_env", "allowed", "origin", "expected"),
    [
        ("local", "", "http://127.0.0.1:5500", True),
        ("local", "https://web.example", "https://web.example", False),
        ("production", "https://web.example/, ", "https://web.example", True),
        ("production", "https://web.example", "https://other.example", False),
        ("production", "", "http://127.0.0.1:5500", False),
        ("production", "*", "https://other.example", False),
    ],
)
def test_cors(app_env: str, allowed: str, origin: str, expected: bool) -> None:
    settings = Settings(_env_file=None, app_env=app_env, allowed_origins=allowed)

    response = TestClient(create_app(settings)).get("/health", headers={"Origin": origin})

    assert (response.headers.get("access-control-allow-origin") == origin) is expected


def test_settings_default_without_env() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_env == "local"
    assert settings.llm_base_url == ""
    assert settings.supabase_url == ""
    assert not settings.is_llm_configured


def test_settings_read_env_and_hide_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BASE_URL", "http://llm.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-secret-value")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "role-secret-value")

    settings = Settings(_env_file=None)

    assert settings.is_llm_configured
    assert "test-secret-value" not in repr(settings)
    assert "role-secret-value" not in repr(settings)


@pytest.mark.parametrize("factory", samples.ALL_TOYS)
def test_validate_toy(client: TestClient, factory) -> None:
    response = client.post("/api/v1/toys/validate", json=factory())

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["valid"] is True
    assert body["template_type"] == factory()["template_type"]
    assert body["substituted_keywords"] == []


def test_validate_toy_reports_substitution(client: TestClient) -> None:
    payload = samples.matching()
    payload["title"] = "뽀로로 버스 찾기"

    body = client.post("/api/v1/toys/validate", json=payload).json()

    assert body["config"]["title"] == "아기 공룡 버스 찾기"
    assert body["substituted_keywords"] == ["뽀로로"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"template_type": "quiz"},
        {**samples.matching(), "answer_index": 9},
        {**samples.matching(), "title": "언어 진단 놀이"},
    ],
)
def test_validate_toy_rejects_invalid(client: TestClient, payload: dict) -> None:
    response = client.post("/api/v1/toys/validate", json=payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_validate_touch_logs(client: TestClient) -> None:
    response = client.post("/api/v1/sessions/touch-logs/validate", json=samples.session_upload())

    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "validated",
        "session_id": "22222222-2222-4222-8222-222222222222",
        "accepted_count": 2,
        "correct_count": 1,
    }


def test_validation_error_does_not_echo_input(client: TestClient) -> None:
    payload = samples.session_upload(child_id="김민준 010-1234-5678")

    response = client.post("/api/v1/sessions/touch-logs/validate", json=payload)

    assert response.status_code == 422
    assert "김민준" not in response.text
    assert "010-1234-5678" not in response.text
