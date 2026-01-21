import json
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from vkbottle import API

settings_path = Path(__file__).parent


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class VKSettings(BaseSettings):
    token_group: str
    group_id: int
    callback_secret: str
    callback_confirmation_code: str


class ServiceSettings(BaseSettings):
    admins: List[int] = Field(default_factory=list)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_nested_delimiter="__", extra="allow"
    )

    vk: VKSettings
    service: ServiceSettings


settings = Settings()  # type: ignore

api = API(settings.vk.token_group)

__ALL__ = [
    settings,
    api,
]
