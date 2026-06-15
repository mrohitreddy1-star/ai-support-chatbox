from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import StrOutputParser
from app.services.ai.prompts import INTENT_CLASSIFICATION_PROMPT, RAG_RESPONSE_PROMPT, SMALLTALK_PROMPT
from app.services.ai.vector_store import vector_store
from app.core.config import settings

class AIService:
    def __init__(self):
        # We will use Gemini as the primary LLM
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-pro-latest", 
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.2
        )
        self.intent_chain = INTENT_CLASSIFICATION_PROMPT | self.llm | StrOutputParser()
        self.rag_chain = RAG_RESPONSE_PROMPT | self.llm | StrOutputParser()
        self.smalltalk_chain = SMALLTALK_PROMPT | self.llm | StrOutputParser()

    def classify_intent(self, user_query: str) -> str:
        try:
            intent = self.intent_chain.invoke({"user_query": user_query}).strip().upper()
            if intent not in ["FAQ", "ESCALATE", "SMALLTALK"]:
                return "FAQ" # Default fallback
            return intent
        except Exception as e:
            print(f"Error classifying intent: {e}")
            return "FAQ"

    def process_query(self, user_query: str, chat_history: str = "") -> dict:
        intent = self.classify_intent(user_query)
        
        if intent == "ESCALATE":
            return {
                "intent": intent,
                "response": "I understand you need more specific help. I'm escalating your request to a human support agent. They will reach out to you shortly."
            }
            
        elif intent == "SMALLTALK":
            response = self.smalltalk_chain.invoke({"user_query": user_query})
            return {
                "intent": intent,
                "response": response
            }
            
        else: # FAQ Intent
            # 1. Retrieve from Vector DB
            results = vector_store.query_faqs(query=user_query, n_results=2)
            
            context = ""
            if results and 'documents' in results and results['documents'][0]:
                context = "\n".join(results['documents'][0])
                
            # 2. Generate response using RAG
            response = self.rag_chain.invoke({
                "context": context,
                "chat_history": chat_history,
                "user_query": user_query
            })
            
            return {
                "intent": intent,
                "response": response,
                "context_used": context
            }

ai_service = AIService()
