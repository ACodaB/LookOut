"""
Central app configuration, loaded from environment variables / .env file.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE,env_file_encoding="utf-8", extra="ignore")

    # Database
    # Defaults to a local SQLite file so the app runs with zero extra setup.
    # Swap to a Postgres URL later if you want, e.g.:
    #   postgresql+psycopg2://user:password@localhost:5432/lookOut
    database_url: str = "sqlite:///./lookOut.db"

    # LLM + embeddings (Gemini covers embeddings, Groq covers everything else except embeddings)
    gemini_api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    # gemini_model: str = "gemini-3.7-flash"
    gemini_embedding_model: str = "gemini-embedding-001"

    # Vector store (Chroma persists to disk here)
    chroma_persist_dir: str = "./chroma_data"

    # Job sources — comma-separated Greenhouse board tokens, e.g. "stripe,notion,airbnb"
    # The token is the slug in a company's job board URL: boards.greenhouse.io/<token>
    target_companies: str = ""

    # App
    app_env: str = "dev"

    # Public demo: read-only, no LLM calls, no auto-fill, no background fetching.
    demo_mode: bool = False
    # Where the semantic search index lives (empty = backend/data/search_index)
    search_index_dir: str = ""
    # Comma-separated origins allowed to call the API (add your Vercel URL when deploying)
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"


settings = Settings()
