# Interview Q&A, Viva Questions & Resume Points

## Interview Questions & Answers
**Q1: How does your intent classification work?**
A: We use a zero-shot/few-shot prompt via LangChain and the Gemini API to analyze the incoming message and categorize it into predefined intents like FAQ, ESCALATE, or GREETING, allowing the system to route the query correctly.

**Q2: Why did you choose FastAPI over Flask or Django?**
A: FastAPI offers asynchronous capabilities out of the box and auto-generates Swagger documentation using Pydantic models. Since our chatbot relies heavily on async I/O operations (calling external AI APIs and webhooks), FastAPI was the optimal choice for performance.

**Q3: Explain the RAG pipeline in your project.**
A: Retrieval-Augmented Generation (RAG) is implemented by storing FAQ data as vector embeddings in ChromaDB using Gemini Embeddings. When a query is classified as an FAQ, the system performs a semantic search to fetch the top K relevant context documents, which are then passed to the LLM to formulate an accurate and conversational answer.

## Viva Questions
1. How do you handle session management across different platforms?
2. What happens if the Gemini API goes down? How does the fallback work?
3. Explain how the Docker Compose file orchestrates the different services.
4. How is JWT authentication utilized in the Admin API?

## Resume Bullet Points
- **AI Chatbot Architect**: Designed and developed a multi-platform chatbot utilizing **FastAPI**, **LangChain**, and the **Google Gemini API**, automating 90%+ of repetitive student queries.
- **Advanced RAG Implementation**: Integrated **ChromaDB** for vector semantic search, improving FAQ retrieval accuracy and response relevance.
- **Full-Stack Development**: Built a premium, glassmorphism-themed admin dashboard using **React** and **Vite** for real-time analytics monitoring.
- **DevOps & Deployment**: Orchestrated microservices deployment using **Docker**, **Docker Compose**, and **Nginx**, and established a CI/CD pipeline via GitHub Actions.

## LinkedIn Project Description
🚀 I'm thrilled to showcase my recent project: an **AI-Powered Multi-Platform Chatbot System** for Internship Support! 

Built with #FastAPI, #React, and #LangChain, this system leverages the Google Gemini LLM and RAG pipelines to provide intelligent, instant support across platforms like WhatsApp and Web. Features include context-aware memory, smart intent routing, and a visually stunning admin dashboard. Fully containerized with #Docker for seamless deployment!
