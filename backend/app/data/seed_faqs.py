"""
Structured demonstration support knowledge base for the Cloud Counselage AI Support Chatbot.
Note: Entries marked as demonstration support data represent sample internship/platform support
guidance and should be replaced with official organization policies in production.
"""

DEMO_FAQS = [
    # 1. Account Support
    {
        "category": "Account Support",
        "question": "How do I create or activate my internship portal account?",
        "answer": (
            "[Demo Support Data] To activate your portal account, open the invitation email sent "
            "after registration, click the verification link, and set a strong password (minimum 8 "
            "characters). If you did not receive the email within 10 minutes, check your spam/junk "
            "folder or contact support with your registered email address."
        ),
        "keywords": "register signup activate account email verification onboarding",
    },
    {
        "category": "Account Support",
        "question": "How can I update my profile details, name, or registered email?",
        "answer": (
            "[Demo Support Data] Log in to your student dashboard, open 'Profile Settings', and edit "
            "your display name, phone number, or GitHub/LinkedIn links. For registered email changes "
            "or name corrections needed on certificates, please request a human support review."
        ),
        "keywords": "profile update name change email edit details certificate name",
    },
    {
        "category": "Account Support",
        "question": "How do I deactivate or delete my support account?",
        "answer": (
            "[Demo Support Data] You can request account deactivation by typing 'escalate to human' "
            "in this chat or emailing your registered support contact. Please include your registered "
            "email ID and reason so an administrator can process the request."
        ),
        "keywords": "delete account deactivate close remove profile",
    },
    # 2. Login Problems
    {
        "category": "Login Problems",
        "question": "I forgot my password. How do I reset it?",
        "answer": (
            "[Demo Support Data] Click 'Forgot Password' on the login screen, enter your registered "
            "email address, and follow the time-limited reset link sent to your inbox. Make sure "
            "Caps Lock is off and avoid copying trailing spaces when entering the new password."
        ),
        "keywords": "forgot password reset recover cannot login",
    },
    {
        "category": "Login Problems",
        "question": "Why am I seeing an 'Invalid credentials' or 'Account locked' error?",
        "answer": (
            "[Demo Support Data] An 'Invalid credentials' error usually means the email or password "
            "does not match. After multiple failed login attempts, accounts are temporarily locked "
            "for 15 minutes as a security measure. Wait 15 minutes and try resetting your password, "
            "or ask to escalate if the lock persists."
        ),
        "keywords": "invalid credentials locked account login error failed attempts",
    },
    {
        "category": "Login Problems",
        "question": "My login session keeps expiring or logging me out automatically.",
        "answer": (
            "[Demo Support Data] Ensure browser cookies and local storage are enabled and that you "
            "are not using an incognito session that clears storage between tabs. If you are on a "
            "shared network with a changing IP, sign out and log back in to refresh your JWT token."
        ),
        "keywords": "session expired logged out token jwt cookies timeout",
    },
    # 3. Technical Issues
    {
        "category": "Technical Issues",
        "question": "My project or task submission upload is failing or stuck.",
        "answer": (
            "[Demo Support Data] Verify that your file size is within the portal limit, your file "
            "format is supported (PDF, ZIP, or valid GitHub repository URL), and your internet "
            "connection is stable. If submitting a GitHub link, ensure the repository is set to "
            "Public or accessible to reviewers."
        ),
        "keywords": "upload error submission failed task github link stuck",
    },
    {
        "category": "Technical Issues",
        "question": "The dashboard or chat page shows a network or 500 server error.",
        "answer": (
            "[Demo Support Data] First, refresh the page and check your internet connection. If you "
            "are running the application locally, confirm that the FastAPI backend is running on "
            "port 8000 and check `/health`. If the issue continues on a live deployment, share the "
            "error message and timestamp with our support team."
        ),
        "keywords": "500 error server error network failed api backend down",
    },
    {
        "category": "Technical Issues",
        "question": "Which browsers and devices are supported by the chatbot interface?",
        "answer": (
            "The AI Support Chatbot web interface works on modern desktop and mobile browsers, "
            "including Google Chrome, Microsoft Edge, Mozilla Firefox, and Safari. Voice input "
            "requires a Chromium-based or compatible browser with microphone permissions enabled."
        ),
        "keywords": "browser compatibility mobile chrome safari firefox voice microphone",
    },
    # 4. General Enquiries
    {
        "category": "General Enquiries",
        "question": "What is the Cloud Counselage AI Support Chatbot?",
        "answer": (
            "The Cloud Counselage AI Support Chatbot is an internship support assistant designed to "
            "answer student and applicant questions instantly 24/7 across Web Chat and Telegram. "
            "It combines a structured Support Knowledge Base (FAQ retrieval) with optional Google "
            "Gemini generative AI and human escalation support."
        ),
        "keywords": "what is cloud counselage chatbot about overview purpose",
    },
    {
        "category": "General Enquiries",
        "question": "What are the human support team hours and how do I talk to a mentor?",
        "answer": (
            "[Demo Support Data] Automated AI and FAQ support is available 24/7. Human support "
            "reviewers typically respond to escalated tickets during standard business hours "
            "(Monday–Friday, 10:00 AM – 6:00 PM IST). Type 'speak to human' or 'escalate' at any "
            "time to log an escalation request."
        ),
        "keywords": "support hours human agent mentor contact email timing",
    },
    {
        "category": "General Enquiries",
        "question": "How can I use the Telegram bot for internship support?",
        "answer": (
            "This system includes a Telegram webhook integration at `/api/v1/telegram/webhook`. "
            "When configured with a `TELEGRAM_BOT_TOKEN` from BotFather, student messages sent on "
            "Telegram are processed through the exact same AI + FAQ knowledge pipeline and session memory."
        ),
        "keywords": "telegram bot webhook botfather mobile messaging",
    },
    # 5. Product & Program Information
    {
        "category": "Product & Program Information",
        "question": "What tracks and domains are covered in the internship support demo?",
        "answer": (
            "[Demo Support Data] Common demonstration internship tracks include Artificial "
            "Intelligence / Machine Learning, Python & Backend Engineering, Full-Stack Web "
            "Development, Data Science, and Cloud/DevOps. Refer to your official cohort welcome "
            "kit for your exact track curriculum."
        ),
        "keywords": "tracks domains internship program curriculum aiml web dev",
    },
    {
        "category": "Product & Program Information",
        "question": "How do internship project evaluations and certificates work?",
        "answer": (
            "[Demo Support Data] Typically, interns complete assigned milestones, submit working "
            "GitHub repositories with documentation, and undergo mentor/project evaluation before "
            "receiving completion certificates. Exact eligibility and timelines depend on your "
            "official cohort guidelines."
        ),
        "keywords": "certificate evaluation completion project milestone grading",
    },
    {
        "category": "Product & Program Information",
        "question": "How does this chatbot answer questions when AI API keys are unavailable?",
        "answer": (
            "The chatbot uses a two-tier architecture: when a `GEMINI_API_KEY` is configured, it "
            "uses Google Gemini grounded with retrieved FAQ context (RAG). When API credentials are "
            "absent or unavailable, it automatically switches to the local TF-IDF FAQ Knowledge Base "
            "and clearly labels each message as `AI Generated`, `FAQ Match`, or `Fallback`."
        ),
        "keywords": "how it works offline fallback gemini faq rag source badge",
    },
    # 6. Troubleshooting
    {
        "category": "Troubleshooting",
        "question": "The chatbot is not loading or responses are very slow. What should I do?",
        "answer": (
            "Try clearing your browser cache or refreshing the page. If responses take longer than "
            "expected, the external LLM API may be rate-limited; the backend automatically falls "
            "back to fast local FAQ matching if Gemini times out or hits a quota limit."
        ),
        "keywords": "slow loading not working freeze timeout cache refresh",
    },
    {
        "category": "Troubleshooting",
        "question": "Voice input (microphone) is not working in the web chat.",
        "answer": (
            "Voice input uses your browser's Web Speech API. Check that: (1) you granted microphone "
            "permission in the browser address bar, (2) you are using Chrome or Edge on localhost/HTTPS, "
            "and (3) your system microphone is not muted. You can always type your question normally."
        ),
        "keywords": "voice speech microphone not working audio permission",
    },
    {
        "category": "Troubleshooting",
        "question": "How do I clear my conversation history and start a fresh chat?",
        "answer": (
            "Click the 'Clear Chat' button in the chat header to wipe messages from the current "
            "session, or click '+ New Conversation' in the sidebar to start a separate support thread."
        ),
        "keywords": "clear chat reset conversation new thread delete history",
    },
]
