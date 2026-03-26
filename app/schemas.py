from uuid import UUID

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    success: bool
    document_id: UUID
    filename: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3)
    top_k: int | None = Field(default=None, ge=1, le=10)


class SourceChunk(BaseModel):
    document_id: UUID
    filename: str
    page_number: int
    score: float
    text: str


class AskResponse(BaseModel):
    answer: str


class DocumentListItem(BaseModel):
    id: UUID
    filename: str
    upload_time: str


class ChatListItem(BaseModel):
    id: UUID
    question: str
    answer: str
    created_at: str
