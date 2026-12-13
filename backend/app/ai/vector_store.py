from typing import Any, Dict, List, Optional
import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from app.core.config import settings
from app.core.logging_config import logger


class ChromaVectorStore:
    """
    Persistent ChromaDB vector store backed by a local ONNX embedding model
    (all-MiniLM-L6-v2, 384 dimensions) for semantic retrieval.
    """

    EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION = 384

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        collection_name: Optional[str] = None,
    ) -> None:
        self.persist_dir = persist_dir or settings.CHROMA_DIR
        self.collection_name = collection_name or settings.CHROMA_COLLECTION_NAME
        self._client: Optional[chromadb.PersistentClient] = None
        self._collection = None
        self._embedding_fn = None

    def _get_embedding_function(self):
        if self._embedding_fn is None:
            self._embedding_fn = DefaultEmbeddingFunction()
        return self._embedding_fn

    def _get_client(self) -> chromadb.PersistentClient:
        if self._client is None:
            self._client = chromadb.PersistentClient(path=self.persist_dir)
        return self._client

    def _get_collection(self):
        if self._collection is None:
            client = self._get_client()
            self._collection = client.get_or_create_collection(
                name=self.collection_name,
                embedding_function=self._get_embedding_function(),
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def reset_connection(self) -> None:
        """Close/drop cached client & collection handles (useful for restart tests)."""
        self._collection = None
        self._client = None

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate dense vector embeddings for a list of strings."""
        if not texts:
            return []
        ef = self._get_embedding_function()
        vectors = ef(texts)
        return [list(map(float, vec)) for vec in vectors]

    def upsert_chunks(
        self,
        ids: List[str],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
    ) -> int:
        """Insert or update document chunks and their metadata in ChromaDB."""
        if not ids:
            return 0
        collection = self._get_collection()
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        return len(ids)

    def query(
        self,
        query_text: str,
        top_k: int = 3,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Perform semantic similarity search and return scored chunks."""
        if not query_text or not query_text.strip():
            return []
        collection = self._get_collection()
        total = collection.count()
        if total == 0:
            return []

        n_results = min(top_k, total)
        kwargs: Dict[str, Any] = {
            "query_texts": [query_text.strip()],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        raw = collection.query(**kwargs)
        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        dists = (raw.get("distances") or [[]])[0]

        results: List[Dict[str, Any]] = []
        for chunk_id, doc, meta, dist in zip(ids, docs, metas, dists):
            # Chroma cosine distance is in [0, 2]; convert to similarity in [0, 1]
            similarity = max(0.0, min(1.0, round(1.0 - float(dist), 4)))
            results.append(
                {
                    "id": chunk_id,
                    "content": doc,
                    "metadata": meta or {},
                    "distance": round(float(dist), 4),
                    "score": similarity,
                }
            )
        results.sort(key=lambda item: item["score"], reverse=True)
        return results

    def delete_by_ids(self, ids: List[str]) -> None:
        if not ids:
            return
        collection = self._get_collection()
        collection.delete(ids=ids)

    def delete_by_source(
        self,
        source_name: str,
        source_type: Optional[str] = None,
    ) -> int:
        collection = self._get_collection()
        if source_type:
            where_filter: Dict[str, Any] = {
                "$and": [{"source": source_name}, {"source_type": source_type}]
            }
        else:
            where_filter = {"source": source_name}
        existing = collection.get(where=where_filter, include=[])
        ids = existing.get("ids") or []
        if ids:
            collection.delete(ids=ids)
        return len(ids)

    def has_source(
        self,
        source_name: str,
        origin: Optional[str] = None,
    ) -> bool:
        collection = self._get_collection()
        if collection.count() == 0:
            return False
        if origin:
            where_filter: Dict[str, Any] = {
                "$and": [{"source": source_name}, {"origin": origin}]
            }
        else:
            where_filter = {"source": source_name}
        existing = collection.get(where=where_filter, include=[])
        return bool(existing.get("ids"))

    def count(self) -> int:
        return self._get_collection().count()

    def list_sources(self) -> List[Dict[str, Any]]:
        collection = self._get_collection()
        if collection.count() == 0:
            return []
        data = collection.get(include=["metadatas"])
        counts: Dict[str, Dict[str, Any]] = {}
        for meta in data.get("metadatas") or []:
            if not meta:
                continue
            src = str(meta.get("source", "unknown"))
            if src not in counts:
                counts[src] = {
                    "source": src,
                    "source_type": meta.get("source_type", "document"),
                    "category": meta.get("category", "General"),
                    "chunk_count": 0,
                }
            counts[src]["chunk_count"] += 1
        return sorted(counts.values(), key=lambda x: x["source"])

    def sync_faqs(self, faqs: List[Any]) -> int:
        """Upsert SQL FAQ records into ChromaDB so FAQs are vector-searchable."""
        if not faqs:
            return 0
        ids: List[str] = []
        docs: List[str] = []
        metas: List[Dict[str, Any]] = []
        for faq in faqs:
            ids.append(f"faq_{faq.id}")
            docs.append(f"Category: {faq.category}\nQuestion: {faq.question}\nAnswer: {faq.answer}")
            metas.append(
                {
                    "source": "faq_database",
                    "source_type": "faq",
                    "faq_id": int(faq.id),
                    "category": str(faq.category),
                    "question": str(faq.question),
                }
            )
        self.upsert_chunks(ids=ids, documents=docs, metadatas=metas)
        logger.info("Synced %d FAQ entries into ChromaDB.", len(ids))
        return len(ids)

    def reconcile_faqs(self, faqs: List[Any]) -> Dict[str, int]:
        """
        Reconcile ChromaDB FAQ vectors with the authoritative SQL FAQ table.
        Removes stale faq_* vectors and upserts all current SQL FAQ records.
        """
        collection = self._get_collection()
        expected_ids = {f"faq_{faq.id}" for faq in faqs}
        existing = collection.get(where={"source_type": "faq"}, include=[])
        existing_ids = set(existing.get("ids") or [])
        stale_ids = sorted(existing_ids - expected_ids)
        if stale_ids:
            collection.delete(ids=stale_ids)
        synced_count = self.sync_faqs(faqs)
        return {"synced": synced_count, "stale_deleted": len(stale_ids)}


vector_store = ChromaVectorStore()
