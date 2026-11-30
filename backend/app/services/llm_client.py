"""OpenAI SDK 호환 LLM 클라이언트.

모든 LLM 호출은 이 모듈을 거칩니다.
- 보내기 전: PII 마스킹, 상업 캐릭터 치환
- 받은 후: 상업 캐릭터 치환, 비진단 원칙 확인
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Literal

from openai import AsyncOpenAI, OpenAIError

from app.core.config import Settings
from app.core.guardrails import (
    assert_non_diagnostic,
    find_labeled_names,
    mask_pii,
    replace_commercial_characters,
)

REQUEST_TIMEOUT_SEC = 30.0
MAX_RETRIES = 2


class LLMTask(StrEnum):
    TOY_JSON = "toy_json"
    HINT = "hint"
    GUARDIAN_REPORT = "guardian_report"
    RAG = "rag"


class ModelTier(StrEnum):
    LIGHT = "light"
    REASONING = "reasoning"


TASK_TIERS: dict[LLMTask, ModelTier] = {
    LLMTask.TOY_JSON: ModelTier.LIGHT,
    LLMTask.HINT: ModelTier.LIGHT,
    LLMTask.GUARDIAN_REPORT: ModelTier.REASONING,
    LLMTask.RAG: ModelTier.REASONING,
}

_MOCK_TOY = {
    "template_type": "matching",
    "title": "같은 과일 찾기",
    "instruction": "위와 같은 과일을 골라 보세요",
    "difficulty": 1,
    "target": {"id": "target", "label": "사과", "emoji": "🍎"},
    "choices": [
        {"id": "apple", "label": "사과", "emoji": "🍎"},
        {"id": "banana", "label": "바나나", "emoji": "🍌"},
    ],
    "answer_index": 0,
}

_MOCK_RESPONSES: dict[LLMTask, str] = {
    LLMTask.TOY_JSON: json.dumps(_MOCK_TOY, ensure_ascii=False),
    LLMTask.HINT: "그림을 한 번 더 천천히 살펴볼까요?",
    LLMTask.GUARDIAN_REPORT: "오늘의 놀이 기록을 정리했어요. 참고 자료로 활용해 주세요.",
    LLMTask.RAG: "관련 자료를 찾지 못했어요. 궁금한 점은 전문가와 상의해 주세요.",
}


@dataclass(frozen=True)
class ChatMessage:
    """텍스트 메시지만 허용합니다. 이미지 · 음성은 보내지 않습니다."""

    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True)
class ModelRoute:
    tier: ModelTier
    model: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    route: ModelRoute
    dry_run: bool


class LLMError(RuntimeError):
    """LLM 호출 관련 오류의 기본 클래스."""


class LLMConfigurationError(LLMError):
    """필요한 환경 변수가 없습니다."""


class LLMRequestError(LLMError):
    """게이트웨이 호출에 실패했거나 응답이 비어 있습니다."""


class LLMClient:
    def __init__(self, settings: Settings, client: AsyncOpenAI | Any | None = None) -> None:
        self._settings = settings
        self._client = client

    @property
    def is_dry_run(self) -> bool:
        """설정이 없으면 Mock으로 응답합니다. 운영 환경에서는 허용하지 않습니다."""
        return not self._settings.is_llm_configured

    def route(self, task: LLMTask) -> ModelRoute:
        """작업 종류에 따라 경량 모델과 추론 모델 중 하나를 고릅니다."""
        tier = TASK_TIERS[task]
        model = (
            self._settings.llm_light_model
            if tier is ModelTier.LIGHT
            else self._settings.llm_reasoning_model
        ).strip()

        if self.is_dry_run:
            return ModelRoute(tier=tier, model=model or f"mock-{tier}")
        if not model:
            raise LLMConfigurationError(f"LLM_{tier.upper()}_MODEL 환경 변수가 필요합니다")
        return ModelRoute(tier=tier, model=model)

    @staticmethod
    def prepare_messages(
        messages: Sequence[ChatMessage], child_names: Sequence[str] = ()
    ) -> list[dict[str, str]]:
        """외부로 보낼 형태로 바꿉니다. 역할과 마스킹한 본문만 남깁니다."""
        # 모든 메시지의 이름을 먼저 모아야 한 메시지에서 알아낸 이름이 다른 메시지에서도
        # 가려지고, [아동A]가 같은 아동을 가리킵니다.
        names = list(child_names)
        for message in messages:
            names.extend(find_labeled_names(message.content))
        return [
            {
                "role": message.role,
                "content": replace_commercial_characters(
                    mask_pii(message.content, names).text
                ).text,
            }
            for message in messages
        ]

    async def complete(
        self,
        task: LLMTask,
        messages: Sequence[ChatMessage],
        *,
        child_names: Sequence[str] = (),
    ) -> LLMResponse:
        """LLM에 요청합니다.

        `child_names`에는 마스킹할 아동 실명을 반드시 전달합니다.
        응답이 비진단 원칙에 어긋나면 `NonDiagnosticViolation`이 발생합니다.
        """
        if not messages:
            raise ValueError("messages가 비어 있습니다")
        if self.is_dry_run and self._settings.is_production:
            raise LLMConfigurationError("운영 환경에는 LLM_BASE_URL과 LLM_API_KEY가 필요합니다")

        route = self.route(task)
        payload = self.prepare_messages(messages, child_names)

        if self.is_dry_run:
            content = _MOCK_RESPONSES[task]
        else:
            content = await self._request(route, payload)

        safe_content = assert_non_diagnostic(replace_commercial_characters(content).text)
        return LLMResponse(content=safe_content, route=route, dry_run=self.is_dry_run)

    async def _request(self, route: ModelRoute, payload: list[dict[str, str]]) -> str:
        if self._client is None:
            self._client = AsyncOpenAI(
                base_url=self._settings.llm_base_url,
                api_key=self._settings.llm_api_key.get_secret_value(),
                timeout=REQUEST_TIMEOUT_SEC,
                max_retries=MAX_RETRIES,
            )
        try:
            completion = await self._client.chat.completions.create(
                model=route.model, messages=payload
            )
        except OpenAIError as error:
            # 요청 본문이 로그에 남지 않도록 오류 종류만 전달합니다.
            raise LLMRequestError(f"LLM 호출에 실패했습니다: {type(error).__name__}") from error

        content = completion.choices[0].message.content if completion.choices else None
        if not content or not content.strip():
            raise LLMRequestError("LLM 응답이 비어 있습니다")
        return content
