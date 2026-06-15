import os
from langchain_community.vectorstores import Chroma
from app.ai.llm_setup import get_embeddings
from app.core.config import settings

CHROMA_DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_data")

def get_vector_store():
    embeddings = get_embeddings()
    # In a real production scenario, we'd connect to a dedicated ChromaDB or FAISS instance
    return Chroma(persist_directory=CHROMA_DB_DIR, embedding_function=embeddings)

def add_faqs_to_db(faqs):
    vector_store = get_vector_store()
    texts = [f"Q: {faq.question}\nA: {faq.answer}" for faq in faqs]
    metadatas = [{"category": faq.category, "id": faq.id} for faq in faqs]
    vector_store.add_texts(texts=texts, metadatas=metadatas)

def search_faqs(query: str, k: int = 3):
    vector_store = get_vector_store()
    results = vector_store.similarity_search(query, k=k)
    return [res.page_content for res in results]
