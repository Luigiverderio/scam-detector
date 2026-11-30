from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_api_key: str = ""
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    llm_model: str = "gemini-4-hydrogen"
    mock_llm: bool = False
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_image_mb: int = 5

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def use_llm(self) -> bool:
        return not self.mock_llm and bool(self.llm_api_key.strip())


settings = Settings()
