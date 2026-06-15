# AI-Powered Multi-Platform Internship Support Chatbot

An enterprise-ready, AI-powered chatbot system designed to handle student and intern queries across multiple platforms (WhatsApp, Telegram, Web, Instagram, Messenger).

## 🚀 Features
- **Multi-Platform Integrations**: Unified webhook for routing platform traffic.
- **RAG Powered AI**: Semantic search on FAQs using LangChain, Google Gemini, and ChromaDB.
- **Intent Classification**: Smart routing between FAQs, Greetings, and Human Escalation.
- **Conversational Memory**: Maintains chat context across sessions using PostgreSQL.
- **Premium Dashboard**: Glassmorphism aesthetic React dashboard for analytics and admin operations.

## 🛠️ Tech Stack
- **Backend**: FastAPI, SQLAlchemy, PostgreSQL, Redis, LangChain, Google Gemini API
- **Frontend**: React, Vite, Custom CSS (Dark/Glass theme)
- **Deployment**: Docker, Docker Compose, Nginx, GitHub Actions (CI/CD)

## 📦 Installation & Setup

1. **Clone the repository**
2. **Setup Environment Variables**:
   Copy `.env.example` to `.env` and fill in your details (especially `GEMINI_API_KEY`).
3. **Run with Docker Compose**:
   ```bash
   docker-compose up -d --build
   ```
4. **Access the application**:
   - Web Dashboard & Chat: `http://localhost:3000`
   - API Docs (Swagger UI): `http://localhost:8000/api/v1/openapi.json`

## 🧪 Testing
```bash
cd backend
pytest
```
