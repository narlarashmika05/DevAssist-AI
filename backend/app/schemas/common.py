from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    environment: str
    database: str
    ai_configured: bool = False
    llm_model: str | None = None
    embedding_model: str | None = None
    knowledge_base_chunks: int = 0


class ErrorResponse(BaseModel):
    detail: str
    code: str
