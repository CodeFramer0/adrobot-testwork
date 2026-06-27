from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/adrobot"
    keitaro_base_url: str = "https://tlgk.host/admin_api/v1"
    keitaro_api_key: str = ""
    keitaro_domain_id: int = 4622
    keitaro_group_id: int = 4970
    keitaro_traffic_source_id: int = 473

    model_config = {"env_prefix": "APP_", "env_file": ".env"}


settings = Settings()
