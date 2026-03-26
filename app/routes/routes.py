from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Chat, Document
from app.db.session import get_db
from app.schemas import AskRequest, AskResponse, ChatListItem, DocumentListItem, UploadResponse
from app.services.rag_service import RAGService, get_rag_service


router = APIRouter(prefix=settings.api_prefix)


@router.post("/upload", response_model=UploadResponse, tags=["documents"])
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    rag_service: RAGService = Depends(get_rag_service),
) -> UploadResponse:
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Invalid file format. Only .pdf files are supported.")

    if file.content_type and file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Invalid file format. Only PDF files are supported.")

    return await rag_service.ingest_pdf(file=file, db=db)


@router.post("/ask", response_model=AskResponse, tags=["chat"])
def ask_question(
    payload: AskRequest,
    db: Session = Depends(get_db),
    rag_service: RAGService = Depends(get_rag_service),
) -> AskResponse:
    return rag_service.answer_question(payload=payload, db=db)


@router.get("/documents", response_model=list[DocumentListItem], tags=["documents"])
def list_documents(db: Session = Depends(get_db)) -> list[DocumentListItem]:
    statement = select(Document).order_by(Document.upload_time.desc()).limit(10)
    documents = db.scalars(statement).all()
    return [
        DocumentListItem(id=document.id, filename=document.filename, upload_time=document.upload_time.isoformat())
        for document in documents
    ]


@router.get("/chats", response_model=list[ChatListItem], tags=["chat"])
def list_chats(db: Session = Depends(get_db)) -> list[ChatListItem]:
    statement = select(Chat).order_by(Chat.created_at.desc()).limit(10)
    chats = db.scalars(statement).all()
    return [
        ChatListItem(
            id=chat.id,
            question=chat.question,
            answer=chat.answer,
            created_at=chat.created_at.isoformat(),
        )
        for chat in chats
    ]
