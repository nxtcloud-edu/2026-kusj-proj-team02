from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = ""
    database_secret_arn: str = ""
    aws_region: str = "ap-northeast-2"
    ai_lambda_name: str = ""
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"
    cognito_user_pool_id: str = ""
    allowed_origins: str = "http://localhost:4173"
    demo_mode: bool = True
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
