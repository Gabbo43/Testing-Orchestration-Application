from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # OpenAI-compatible chat completions surface - both Ollama and vLLM expose
    # this, so swapping engines is a config change, not a code change (KAN-13).
    llm_base_url: str = "http://ollama:11434/v1"
    llm_model: str = "llama3.2:3b"
    llm_timeout_seconds: float = 120.0


settings = Settings()
