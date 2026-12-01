"""환경 변수 기반 설정.

URL과 키는 코드에 두지 않습니다. 값이 없어도 헬스체크와 테스트는 기동합니다.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnv = Literal["local", "test", "staging", "production"]

# 실행 위치와 관계없이 backend/.env 를 읽습니다. 파일이 없으면 건너뜁니다.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """애플리케이션 설정. 필드명의 대문자 형태가 환경 변수 이름입니다."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

    app_env: AppEnv = "local"

    llm_base_url: str = ""
    llm_api_key: SecretStr = SecretStr("")
    llm_light_model: str = ""
    llm_reasoning_model: str = ""

    supabase_url: str = ""
    supabase_anon_key: SecretStr = SecretStr("")
    supabase_service_role_key: SecretStr = SecretStr("")

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_llm_configured(self) -> bool:
        """LLM 게이트웨이 주소와 키가 모두 있을 때만 실제 호출이 가능합니다."""
        return bool(self.llm_base_url.strip() and self.llm_api_key.get_secret_value().strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
