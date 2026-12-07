from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    similarity_threshold: float = Field(default=0.45, ge=0, le=1)
    search_top_k: int = Field(default=6, ge=1, le=50)
    weight_rules: float = Field(default=25, gt=0, le=100)
    weight_semantic: float = Field(default=40, gt=0, le=100)
    weight_deadline: float = Field(default=15, gt=0, le=100)
    weight_freshness: float = Field(default=10, gt=0, le=100)
    weight_completeness: float = Field(default=10, gt=0, le=100)
    urgency_days: int = Field(default=60, ge=1)
    freshness_days: int = Field(default=365, ge=1)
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
