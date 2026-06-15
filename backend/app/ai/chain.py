from app.ai.llm_setup import get_llm
from app.ai.vector_db import search_faqs
from app.ai.prompts import INTENT_CLASSIFICATION_PROMPT, FAQ_RESPONSE_PROMPT, GENERAL_RESPONSE_PROMPT
from langchain.chains import LLMChain

def detect_intent(user_message: str) -> str:
    llm = get_llm()
    chain = LLMChain(llm=llm, prompt=INTENT_CLASSIFICATION_PROMPT)
    response = chain.run(user_message=user_message)
    return response.strip().upper()

def generate_faq_response(user_message: str) -> str:
    llm = get_llm()
    context_docs = search_faqs(user_message)
    context_str = "\n\n".join(context_docs) if context_docs else "No relevant FAQs found."
    
    chain = LLMChain(llm=llm, prompt=FAQ_RESPONSE_PROMPT)
    return chain.run(context=context_str, user_message=user_message)

def generate_general_response(user_message: str, chat_history: str = "") -> str:
    llm = get_llm()
    chain = LLMChain(llm=llm, prompt=GENERAL_RESPONSE_PROMPT)
    return chain.run(chat_history=chat_history, user_message=user_message)

def process_chat_message(user_message: str, session_id: int) -> tuple[str, str]:
    """
    Main entry point for processing a chat message.
    Returns a tuple of (bot_response_text, intent).
    """
    try:
        intent = detect_intent(user_message)
        
        if "FAQ" in intent:
            response_text = generate_faq_response(user_message)
        elif "ESCALATE" in intent:
            response_text = "I understand this is a complex issue. I am escalating your chat to a human agent. Please hold on."
        elif "GREETING" in intent:
            response_text = "Hello! Welcome to the Internship Support Chat. How can I assist you today?"
        else:
            # Fallback to general conversation
            response_text = generate_general_response(user_message)
            
        return response_text, intent
    except Exception as e:
        # Graceful fallback in case of API failure
        return "I'm currently experiencing technical difficulties. Please try again later.", "ERROR"
