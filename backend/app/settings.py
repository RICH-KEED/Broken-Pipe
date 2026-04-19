from urllib.parse import urlparse, urlunparse

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _normalize_neo4j_uri(uri: str) -> str:
    """
    Single-instance Neo4j (e.g. Docker) must use bolt://, not neo4j://.
    neo4j:// enables routing and fails with 'Unable to retrieve routing information'
    when there is no cluster. Do not rewrite neo4j+s:// or neo4j+ssc:// (Aura).
    """
    u = uri.strip()
    p = urlparse(u)
    if p.scheme == "neo4j":
        return urlunparse(("bolt", p.netloc, p.path or "", "", p.query, p.fragment))
    return u


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    groq_api_key: str = ""
    # llama-3.1-70b-versatile was decommissioned on Groq; see https://console.groq.com/docs/deprecations
    # llama-3.1-8b-instant is ~10x faster than 70b for conversational use.
    # Switch to llama-3.3-70b-versatile in .env for higher quality.
    groq_model: str = "llama-3.1-8b-instant"

    ollama_url: str = "http://localhost:11434"
    ollama_embed_model: str = "nomic-embed-text:v1.5"

    neo4j_uri: str = "bolt://localhost:7687"

    @field_validator("neo4j_uri", mode="before")
    @classmethod
    def neo4j_uri_use_bolt_for_standalone(cls, v: str) -> str:
        if v is None or not str(v).strip():
            return "bolt://localhost:7687"
        return _normalize_neo4j_uri(str(v))
    neo4j_user: str = "neo4j"
    neo4j_password: str = "please-change"

    redis_url: str = "redis://localhost:6379/0"
    message_queue_enabled: bool = False

    vector_dim: int = 768
    memory_top_k: int = 3

    # Run Groq JSON extraction (entities + relations) before storing an ingest.
    ingest_llm_extract: bool = True

    # Max prior Message nodes to send to Groq (not counting the new user line).
    chat_history_max_messages: int = 10

    # When true, POST /v1/agents/register can add in-memory agents (dev only; not persisted).
    allow_dynamic_agent_registration: bool = False

    # Path to the Firebase Admin SDK service-account JSON.
    # Download from: Firebase Console → Project Settings → Service Accounts → Generate new private key
    # Leave empty to disable FCM push (polling still works).
    firebase_credentials_path: str = ""


settings = Settings()

