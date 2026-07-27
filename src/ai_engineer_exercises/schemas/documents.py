from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Document(StrictModel):
    document_id: int = Field(ge=100_000, le=999_999)
    text: str = Field(min_length=1, max_length=10000)
    source: str = Field(min_length=1, max_length=255)
    metadata: dict[str, str] | None = None


class DocumentChunk(StrictModel):
    document_id: int
    chunk_id: int = Field(ge=1, le=1000)
    chunk_text: str = Field(min_length=3, max_length=1000)

    @field_validator(
        "document_id"
    )  # learning purpose: shows how to use a class method validator
    @classmethod
    def validate_document_id(cls, value: int) -> int:
        if not (100_000 <= value <= 999_999):
            raise ValueError("document_id must be a 6-digit number")
        return value

    @field_validator(
        "chunk_text", mode="before"
    )  # learning purpose: shows how to use a class method validator
    @classmethod
    def validate_chunk_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Chunk text cannot be empty or whitespace.")
        return value


class SearchQuery(StrictModel):
    query_text: str = Field(min_length=3, max_length=500)

    @field_validator("query_text", mode="before")
    @classmethod
    def validate_query_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Query text cannot be empty or whitespace.")
        return value


class SearchResult(StrictModel):
    document_id: int = Field(ge=100_000, le=999_999)
    chunk_id: int = Field(ge=1, le=1000)
    chunk_text: str = Field(min_length=3, max_length=1000)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    score: float = Field(ge=0.0, le=1.0)
