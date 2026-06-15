import os
import chromadb
from chromadb.config import Settings
from app.core.config import settings

class VectorStoreManager:
    def __init__(self):
        # We will use persistent local storage for ChromaDB in this example.
        # In a real production cluster, you would connect to a standalone ChromaDB server.
        persist_directory = os.path.join(os.path.dirname(os.path.dirname(__file__)), "../../chroma_data")
        os.makedirs(persist_directory, exist_ok=True)
        
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # Create or get a collection for FAQs
        self.faq_collection = self.client.get_or_create_collection(
            name="faq_collection",
            metadata={"hnsw:space": "cosine"}
        )
    
    def add_faqs(self, documents: list[str], metadatas: list[dict], ids: list[str]):
        """Add new FAQ items to the vector store"""
        # Note: we let Chroma use its default sentence-transformers embedding function
        # Or we can pass a custom one.
        self.faq_collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        
    def query_faqs(self, query: str, n_results: int = 3):
        """Query the vector store for relevant FAQs"""
        results = self.faq_collection.query(
            query_texts=[query],
            n_results=n_results
        )
        return results

vector_store = VectorStoreManager()
