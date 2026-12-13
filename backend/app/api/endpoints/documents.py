from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from app.ai.ingestion import SUPPORTED_EXTENSIONS, ingest_document_bytes
from app.ai.vector_store import vector_store
from app.api.deps import get_current_admin
from app.core.config import settings
from app.models.user import User

router = APIRouter()

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


RESERVED_SOURCES = {"faq_database"}


@router.get("/")
def list_indexed_documents(
    current_admin: User = Depends(get_current_admin),
):
    """List all document sources currently indexed in ChromaDB (Admin only)."""
    return {
        "collection": vector_store.collection_name,
        "embedding_model": vector_store.EMBEDDING_MODEL_NAME,
        "embedding_dimension": vector_store.EMBEDDING_DIMENSION,
        "total_chunks": vector_store.count(),
        "sources": vector_store.list_sources(),
    }


@router.post("/ingest", status_code=status.HTTP_201_CREATED)
async def ingest_document(
    file: UploadFile = File(...),
    category: str = Form("Knowledge Document"),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
    current_admin: User = Depends(get_current_admin),
):
    """Upload and ingest a TXT, Markdown, or PDF file into ChromaDB."""
    filename = file.filename or ""
    content_bytes = await file.read()
    if len(content_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds 5 MB limit.",
        )

    effective_size = chunk_size if chunk_size is not None else settings.RAG_CHUNK_SIZE
    effective_overlap = (
        chunk_overlap if chunk_overlap is not None else settings.RAG_CHUNK_OVERLAP
    )

    try:
        result = ingest_document_bytes(
            filename=filename,
            content_bytes=content_bytes,
            category=category,
            chunk_size=effective_size,
            chunk_overlap=effective_overlap,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {
        "status": "ingested",
        "supported_formats": sorted(SUPPORTED_EXTENSIONS),
        **result,
    }


@router.delete("/{source_name}")
def delete_indexed_document(
    source_name: str,
    current_admin: User = Depends(get_current_admin),
):
    """Delete all ChromaDB document chunks belonging to a given source."""
    normalized = source_name.strip()
    if not normalized or normalized in RESERVED_SOURCES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source '{source_name}' is reserved or invalid and cannot be deleted via documents.",
        )

    deleted_count = vector_store.delete_by_source(normalized, source_type="document")
    if deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No indexed document chunks found for source '{normalized}'.",
        )
    return {
        "status": "deleted",
        "source": normalized,
        "chunks_deleted": deleted_count,
    }
