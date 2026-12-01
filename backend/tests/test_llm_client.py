import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from openai import OpenAIError

from app.core.config import Settings
from app.core.guardrails import NonDiagnosticViolation
from app.schemas.toy import toy_config_adapter
from app.services.llm_client import (
    ChatMessage,
    LLMClient,
    LLMConfigurationError,
    LLMRequestError,
    LLMTask,
    ModelTier,
)


class FakeOpenAI:
    """네트워크 없이 요청 내용을 기록하는 대역."""

    def __init__(self, reply: str | None = "좋아요", error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._reply = reply
        self._error = error
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        message = SimpleNamespace(content=self._reply)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def live_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "app_env": "test",
        "llm_base_url": "http://llm.invalid/v1",
        "llm_api_key": "test-key",
        "llm_light_model": "light-model",
        "llm_reasoning_model": "reasoning-model",
        **overrides,
    }
    return Settings(_env_file=None, **values)


def run(client: LLMClient, task: LLMTask, text: str = "안녕", **kwargs: Any):
    return asyncio.run(client.complete(task, [ChatMessage("user", text)], **kwargs))


ROUTES = [
    (LLMTask.TOY_JSON, ModelTier.LIGHT),
    (LLMTask.HINT, ModelTier.LIGHT),
    (LLMTask.GUARDIAN_REPORT, ModelTier.REASONING),
    (LLMTask.RAG, ModelTier.REASONING),
]


@pytest.mark.parametrize(("task", "tier"), ROUTES)
def test_mock_routing(settings: Settings, task: LLMTask, tier: ModelTier) -> None:
    response = run(LLMClient(settings), task)

    assert response.dry_run is True
    assert response.route.tier is tier
    assert response.route.model == f"mock-{tier}"
    assert response.content


@pytest.mark.parametrize(("task", "tier"), ROUTES)
def test_live_routing(task: LLMTask, tier: ModelTier) -> None:
    fake = FakeOpenAI()

    response = run(LLMClient(live_settings(), fake), task)

    assert response.dry_run is False
    assert fake.calls[0]["model"] == f"{tier}-model"


def test_dry_run_does_not_call_gateway(settings: Settings) -> None:
    fake = FakeOpenAI()

    run(LLMClient(settings, fake), LLMTask.HINT)

    assert fake.calls == []


def test_mock_toy_json_passes_schema(settings: Settings) -> None:
    response = run(LLMClient(settings), LLMTask.TOY_JSON)

    assert toy_config_adapter.validate_json(response.content).template_type == "matching"


def test_pii_is_masked_before_external_call() -> None:
    fake = FakeOpenAI()
    messages = [
        ChatMessage("system", "아동명: 김민준"),
        ChatMessage("user", "민준이 연락처 010-1234-5678, 뽀로로를 좋아해요"),
    ]

    asyncio.run(LLMClient(live_settings(), fake).complete(LLMTask.GUARDIAN_REPORT, messages))

    assert fake.calls[0]["messages"] == [
        {"role": "system", "content": "아동명: [아동A]"},
        {"role": "user", "content": "[아동A]이 연락처 [전화번호], 아기 공룡을 좋아해요"},
    ]


def test_masking_keeps_message_boundaries() -> None:
    messages = [
        ChatMessage("system", "서연이는 강남구"),
        ChatMessage("user", "테헤란로 3 근처 놀이"),
        ChatMessage("user", "아이 이름은 서연이야"),
    ]

    payload = LLMClient.prepare_messages(messages)

    assert [message["role"] for message in payload] == ["system", "user", "user"]
    assert payload[0]["content"] == "[아동A]이는 강남구"
    assert payload[2]["content"] == "아이 이름은 [아동A]이야"


def test_known_child_name_is_masked() -> None:
    fake = FakeOpenAI()

    run(LLMClient(live_settings(), fake), LLMTask.HINT, "서연이에게 힌트", child_names=["이서연"])

    assert fake.calls[0]["messages"][0]["content"] == "[아동A]이에게 힌트"


def test_output_with_forbidden_term_is_blocked() -> None:
    client = LLMClient(live_settings(), FakeOpenAI("언어 지연으로 진단됩니다"))

    with pytest.raises(NonDiagnosticViolation):
        run(client, LLMTask.GUARDIAN_REPORT)


def test_output_commercial_character_is_replaced() -> None:
    client = LLMClient(live_settings(), FakeOpenAI("티니핑을 찾아요"))

    assert run(client, LLMTask.HINT).content == "알록달록 과일을 찾아요"


@pytest.mark.parametrize(
    "fake", [FakeOpenAI(reply=None), FakeOpenAI(reply="  "), FakeOpenAI(error=OpenAIError("x"))]
)
def test_request_failure(fake: FakeOpenAI) -> None:
    with pytest.raises(LLMRequestError):
        run(LLMClient(live_settings(), fake), LLMTask.HINT)


def test_missing_model_name() -> None:
    client = LLMClient(live_settings(llm_reasoning_model=""), FakeOpenAI())

    with pytest.raises(LLMConfigurationError, match="LLM_REASONING_MODEL"):
        run(client, LLMTask.RAG)


def test_production_never_returns_mock() -> None:
    settings = Settings(_env_file=None, app_env="production")

    with pytest.raises(LLMConfigurationError):
        run(LLMClient(settings), LLMTask.HINT)


def test_real_sdk_client_is_configured_from_settings() -> None:
    """실제 SDK 객체가 설정값으로 만들어지는지 확인합니다. 요청은 전송 단계에서 가로챕니다."""
    client = LLMClient(live_settings(llm_base_url="http://127.0.0.1:9/v1"))
    captured: dict[str, Any] = {}

    async def scenario() -> None:
        from openai import AsyncOpenAI

        original = AsyncOpenAI.__init__

        def spy(self: Any, **kwargs: Any) -> None:
            captured.update(kwargs)
            original(self, **{**kwargs, "max_retries": 0})

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(AsyncOpenAI, "__init__", spy)
            with pytest.raises(LLMRequestError):
                await client.complete(LLMTask.HINT, [ChatMessage("user", "안녕")])

    asyncio.run(scenario())

    assert captured["base_url"] == "http://127.0.0.1:9/v1"
    assert captured["api_key"] == "test-key"
