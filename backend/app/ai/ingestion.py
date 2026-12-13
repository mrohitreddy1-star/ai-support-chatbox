from io import BytesIO
import os
import re
from typing import Any, Dict, List, Optional
from pypdf import PdfReader
from pypdf.errors import PyPdfError
from app.ai.vector_store import ChromaVectorStore, vector_store
from app.core.config import settings
from app.core.logging_config import logger

SUPPORTED_EXTENSIONS = {".txt", ".md", ".markdown", ".pdf"}


def extract_text_from_bytes(filename: str, content_bytes: bytes) -> str:
    """Extract clean text from TXT, Markdown, or PDF file bytes."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}."
        )
    if not content_bytes:
        raise ValueError("Uploaded file is empty.")

    if ext == ".pdf":
        try:
            reader = PdfReader(BytesIO(content_bytes))
            if reader.is_encrypted:
                raise ValueError(
                    f"Encrypted PDF file '{filename}' is not supported. Please upload an unencrypted PDF."
                )
            pages: List[str] = []
            for page in reader.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    pages.append(page_text.strip())
            text = "\n\n".join(pages)
        except PyPdfError as exc:
            raise ValueError(f"Invalid or corrupted PDF file '{filename}': {exc}") from exc
    else:
        try:
            text = content_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = content_bytes.decode("latin-1")

    cleaned = re.sub(r"\r\n?", "\n", text).strip()
    if not cleaned:
        raise ValueError(f"No readable text could be extracted from '{filename}'.")
    return cleaned


def chunk_text(
    text: str,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[str]:
    """
    Split text into overlapping chunks while preferring paragraph/sentence/word boundaries.
    """
    size = chunk_size if chunk_size is not None else settings.RAG_CHUNK_SIZE
    overlap = chunk_overlap if chunk_overlap is not None else settings.RAG_CHUNK_OVERLAP

    if size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= size:
        raise ValueError("chunk_overlap must be >= 0 and strictly less than chunk_size.")

    cleaned = re.sub(r"\n{3,}", "\n\n", (text or "").strip())
    if not cleaned:
        return []
    if len(cleaned) <= size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    text_len = len(cleaned)

    while start < text_len:
        end = min(start + size, text_len)
        if end < text_len:
            # Prefer breaking at paragraph, newline, sentence end, or space
            window = cleaned[start:end]
            split_idx = -1
            for sep in ("\n\n", "\n", ". ", " "):
                pos = window.rfind(sep)
                if pos > size // 3:
                    split_idx = pos + (1 if sep == ". " else 0)
                    break
            if split_idx > 0:
                end = start + split_idx

        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break
        start = max(end - overlap, start + 1)

    return chunks


def _sanitize_source_id(filename: str) -> str:
    base = os.path.basename(filename or "document")
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", base).strip("_") or "document"


def ingest_document_bytes(
    filename: str,
    content_bytes: bytes,
    category: str = "Knowledge Document",
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    origin: str = "uploaded",
    store: Optional[ChromaVectorStore] = None,
) -> Dict[str, Any]:
    """Extract, chunk, embed, and store a document in ChromaDB."""
    target_store = store or vector_store
    source_name = os.path.basename(filename)
    ext = os.path.splitext(source_name)[1].lower()

    text = extract_text_from_bytes(source_name, content_bytes)
    chunks = chunk_text(text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    if not chunks:
        raise ValueError(f"Document '{source_name}' produced zero text chunks.")

    # Replace any previous document chunks for the same source filename (never touching FAQs)
    target_store.delete_by_source(source_name, source_type="document")

    safe_name = _sanitize_source_id(source_name)
    total_chunks = len(chunks)
    ids = [f"doc_{safe_name}_{idx}" for idx in range(total_chunks)]
    metadatas = [
        {
            "source": source_name,
            "source_type": "document",
            "origin": origin,
            "file_type": ext.lstrip("."),
            "category": category,
            "chunk_index": idx,
            "total_chunks": total_chunks,
        }
        for idx in range(total_chunks)
    ]

    inserted = target_store.upsert_chunks(ids=ids, documents=chunks, metadatas=metadatas)
    logger.info("Ingested '%s' (%s) into ChromaDB (%d chunks).", source_name, origin, inserted)
    return {
        "source": source_name,
        "origin": origin,
        "file_type": ext.lstrip("."),
        "category": category,
        "chunks_ingested": inserted,
        "characters_extracted": len(text),
        "embedding_model": target_store.EMBEDDING_MODEL_NAME,
        "embedding_dimension": target_store.EMBEDDING_DIMENSION,
    }


def ingest_directory(
    directory_path: str,
    category: str = "Support Guide",
    origin: str = "bundled",
    skip_if_uploaded: bool = True,
    store: Optional[ChromaVectorStore] = None,
) -> List[Dict[str, Any]]:
    """Ingest all supported documents from a local directory into ChromaDB."""
    if not os.path.isdir(directory_path):
        return []
    target_store = store or vector_store
    results: List[Dict[str, Any]] = []
    for entry in sorted(os.listdir(directory_path)):
        ext = os.path.splitext(entry)[1].lower()
        if ext not in SUPPORTED_EXTENSIONS:
            continue
        full_path = os.path.join(directory_path, entry)
        if not os.path.isfile(full_path):
            continue
        if skip_if_uploaded and target_store.has_source(entry, origin="uploaded"):
            logger.info(
                "Skipping bundled document '%s' because a user-uploaded version exists.",
                entry,
            )
            continue
        with open(full_path, "rb") as f:
            content = f.read()
        results.append(
            ingest_document_bytes(
                filename=entry,
                content_bytes=content,
                category=category,
                origin=origin,
                store=target_store,
            )
        )
    return results
