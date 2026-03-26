from functools import lru_cache
import logging
from uuid import UUID

from fastapi import HTTPException, UploadFile
import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Chat, Document, DocumentChunk
from app.schemas import AskRequest, AskResponse, UploadResponse
from app.services.llm_service import GroqService
from app.services.pdf_service import PDFService


logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self) -> None:
        self.embedding_model = SentenceTransformer(settings.embedding_model)
        self.llm_service = GroqService()

    async def ingest_pdf(self, file: UploadFile, db: Session) -> UploadResponse:
        logger.info("Starting PDF ingestion for file=%s", file.filename)
        saved_path = await PDFService.save_upload(file)
        logger.info("Saved uploaded PDF to path=%s", saved_path)
        pages = PDFService.extract_pages(saved_path)
        logger.info("Extracted %s non-empty pages from file=%s", len(pages), file.filename)

        if not pages:
            saved_path.unlink(missing_ok=True)
            logger.warning("PDF ingestion failed: no extractable text for file=%s", file.filename)
            raise HTTPException(status_code=400, detail="Empty PDF or no extractable text found")

        chunks = PDFService.chunk_pages(pages)
        logger.info("Created %s chunks for file=%s", len(chunks), file.filename)
        if not chunks:
            logger.warning("PDF ingestion failed: no chunks created for file=%s", file.filename)
            raise HTTPException(status_code=400, detail="Unable to create chunks from PDF")

        document = Document(
            filename=file.filename or saved_path.name,
            storage_path=str(saved_path),
            page_count=len(pages),
            chunk_count=len(chunks),
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        logger.info("Stored document metadata document_id=%s filename=%s", document.id, document.filename)

        embeddings = self.embedding_model.encode(
            [str(chunk["text"]) for chunk in chunks],
            convert_to_numpy=True,
            normalize_embeddings=False,
        ).astype("float32")
        logger.info("Generated embeddings shape=%s for document_id=%s", embeddings.shape, document.id)

        chunk_rows = [
            DocumentChunk(
                document_id=document.id,
                page_number=int(chunk["page_number"]),
                chunk_text=str(chunk["text"]),
                embedding=embedding.tolist(),
            )
            for chunk, embedding in zip(chunks, embeddings, strict=True)
        ]
        db.add_all(chunk_rows)
        db.commit()
        logger.info("Inserted %s chunk rows into database for document_id=%s", len(chunk_rows), document.id)

        return UploadResponse(
            success=True,
            document_id=document.id,
            filename=document.filename,
        )

    def answer_question(self, payload: AskRequest, db: Session) -> AskResponse:
        logger.info("Received question=%s", payload.question)
        top_k = payload.top_k or settings.top_k
        chunk_count = db.query(DocumentChunk).count()
        logger.info("Database currently has chunk_count=%s", chunk_count)
        if chunk_count == 0:
            logger.warning("Question rejected because no chunks exist in database")
            raise HTTPException(
                status_code=400,
                detail="No indexed chunks found. Upload a PDF after database migration is complete.",
            )

        query_embedding = self.embedding_model.encode(
            [payload.question],
            convert_to_numpy=True,
            normalize_embeddings=False,
        )[0].astype("float32")

        statement = (
            select(DocumentChunk, Document.filename)
            .join(Document, DocumentChunk.document_id == Document.id)
        )
        rows = db.execute(statement).all()
        logger.info("Loaded %s chunk rows from database for similarity scoring", len(rows))

        query_norm = float(np.linalg.norm(query_embedding))
        scored_chunks: list[dict] = []
        for chunk, filename in rows:
            chunk_embedding = np.asarray(chunk.embedding, dtype="float32")
            chunk_norm = float(np.linalg.norm(chunk_embedding))
            if query_norm == 0.0 or chunk_norm == 0.0:
                score = 0.0
            else:
                score = float(np.dot(query_embedding, chunk_embedding) / (query_norm * chunk_norm))

            scored_chunks.append(
                {
                    "document_id": str(chunk.document_id),
                    "filename": filename,
                    "page_number": chunk.page_number,
                    "text": chunk.chunk_text,
                    "score": score,
                }
            )

        scored_chunks.sort(key=lambda item: item["score"], reverse=True)
        retrieved = scored_chunks[:top_k]
        logger.info("Selected %s top chunks for question after similarity scoring", len(retrieved))

        if retrieved:
            for index, item in enumerate(retrieved[:3], start=1):
                logger.info(
                    "Top chunk %s: document_id=%s filename=%s page=%s score=%.4f preview=%s",
                    index,
                    item["document_id"],
                    item["filename"],
                    item["page_number"],
                    item["score"],
                    item["text"][:200],
                )

        if not retrieved:
            logger.warning("No relevant chunks found for question=%s", payload.question)
            raise HTTPException(status_code=404, detail="No relevant content found in the database for this question.")

        try:
            answer = self.llm_service.generate_answer(question=payload.question, contexts=retrieved)
        except RuntimeError as exc:
            logger.exception("Groq generation failed for question=%s", payload.question)
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        logger.info("Generated answer length=%s for question=%s", len(answer), payload.question)

        chat = Chat(
            question=payload.question,
            answer=answer,
            document_id=UUID(retrieved[0]["document_id"]) if retrieved else None,
        )
        db.add(chat)
        db.commit()
        logger.info("Stored chat row for question=%s", payload.question)
        return AskResponse(answer=answer)


@lru_cache
def get_rag_service() -> RAGService:
    return RAGService()
