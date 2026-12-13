import React, { useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  BookOpen,
  Bot,
  Menu,
  MessageSquarePlus,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  User,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import {
  clearSessionMessages,
  createChatSession,
  deleteChatSession,
  extractErrorMessage,
  getSessionMessages,
  listChatSessions,
  sendChatMessage,
  submitFeedback,
} from '../services/api';
import './SupportChat.css';

const STARTER_PROMPTS = [
  {
    category: 'Account Support',
    question: 'How do I create or activate my internship portal account?',
  },
  {
    category: 'Login Problems',
    question: 'I forgot my password. How do I reset it?',
  },
  {
    category: 'Technical Issues',
    question: 'My project or task submission upload is failing or stuck.',
  },
  {
    category: 'Program Information',
    question: 'How do internship project evaluations and certificates work?',
  },
  {
    category: 'General Enquiries',
    question: 'How can I use the Telegram bot for internship support?',
  },
  {
    category: 'Escalation',
    question: 'I would like to escalate my issue to a human support agent.',
  },
];

function getOrCreatePlatformId() {
  const key = 'cc_support_platform_id';
  let existing = localStorage.getItem(key);
  if (!existing) {
    existing = `web-user-${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem(key, existing);
  }
  return existing;
}

function renderSourceBadge(source) {
  if (source === 'ai') {
    return (
      <span className="source-badge ai">
        <Sparkles size={11} /> AI Generated
      </span>
    );
  }
  if (source === 'faq') {
    return (
      <span className="source-badge faq">
        <BookOpen size={11} /> FAQ Knowledge Base
      </span>
    );
  }
  return <span className="source-badge fallback">Smart Fallback</span>;
}

const SupportChat = ({ health }) => {
  const [platformId] = useState(getOrCreatePlatformId);
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [lastFailedMessage, setLastFailedMessage] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [feedbackGiven, setFeedbackGiven] = useState({});
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [ttsEnabled, setTtsEnabled] = useState(false);
  const [isListening, setIsListening] = useState(false);

  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const loadSessions = async (selectFirst = true) => {
    try {
      const list = await listChatSessions(platformId);
      setSessions(list);
      if (selectFirst && list.length > 0 && activeSessionId === null) {
        setActiveSessionId(list[0].id);
      }
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not load conversation history.'));
    }
  };

  useEffect(() => {
    loadSessions(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!activeSessionId) {
      setMessages([]);
      return;
    }
    let cancelled = false;
    const fetchMessages = async () => {
      setIsLoadingHistory(true);
      try {
        const data = await getSessionMessages(activeSessionId);
        if (!cancelled) {
          setMessages(data);
        }
      } catch (err) {
        if (!cancelled) {
          setErrorMsg(extractErrorMessage(err, 'Failed to load session messages.'));
        }
      } finally {
        if (!cancelled) setIsLoadingHistory(false);
      }
    };
    fetchMessages();
    return () => {
      cancelled = true;
    };
  }, [activeSessionId]);

  const speakText = (text) => {
    if (!ttsEnabled || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    window.speechSynthesis.speak(utterance);
  };

  const handleSend = async (overrideText = null) => {
    const raw = overrideText !== null ? overrideText : input;
    const trimmed = raw.trim();
    if (!trimmed) {
      setErrorMsg('Please enter a support question before sending.');
      return;
    }
    if (trimmed.length > 2000) {
      setErrorMsg('Message is too long (maximum 2000 characters).');
      return;
    }
    if (isLoading) return;

    setErrorMsg('');
    setLastFailedMessage('');
    if (overrideText === null) setInput('');
    setSuggestions([]);

    const optimisticUserMsg = {
      id: `temp-${Date.now()}`,
      sender_type: 'user',
      content: trimmed,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);
    setIsLoading(true);

    try {
      const result = await sendChatMessage({
        message: trimmed,
        platformId,
        sessionId: activeSessionId,
        platform: 'web',
      });

      setActiveSessionId(result.session_id);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticUserMsg.id),
        result.user_message,
        result.bot_message,
      ]);
      setSuggestions(result.suggested_questions || []);
      speakText(result.bot_message.content);
      await loadSessions(false);
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
      setLastFailedMessage(trimmed);
      setErrorMsg(extractErrorMessage(err, 'Failed to get response from chatbot.'));
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewConversation = async () => {
    setErrorMsg('');
    setSuggestions([]);
    try {
      const created = await createChatSession(platformId, 'New Support Conversation');
      setSessions((prev) => [created, ...prev]);
      setActiveSessionId(created.id);
      setMessages([]);
      setSidebarOpen(false);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not start a new conversation.'));
    }
  };

  const handleClearChat = async () => {
    if (!activeSessionId) {
      setMessages([]);
      return;
    }
    setErrorMsg('');
    try {
      await clearSessionMessages(activeSessionId);
      setMessages([]);
      setSuggestions([]);
      await loadSessions(false);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Failed to clear conversation.'));
    }
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    try {
      await deleteChatSession(sessionId);
      const remaining = sessions.filter((s) => s.id !== sessionId);
      setSessions(remaining);
      if (activeSessionId === sessionId) {
        setActiveSessionId(remaining.length > 0 ? remaining[0].id : null);
        setMessages([]);
      }
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not delete conversation.'));
    }
  };

  const handleFeedback = async (messageId, rating) => {
    if (!activeSessionId) return;
    try {
      await submitFeedback({
        sessionId: activeSessionId,
        messageId,
        rating,
      });
      setFeedbackGiven((prev) => ({ ...prev, [messageId]: rating }));
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not save feedback.'));
    }
  };

  const toggleVoiceInput = () => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setErrorMsg('Voice input is not supported in this browser. Please use Chrome or Edge.');
      return;
    }
    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
    };
    recognition.onerror = () => {
      setIsListening(false);
      setErrorMsg('Microphone capture failed or permission was denied.');
    };
    recognition.onend = () => {
      setIsListening(false);
    };
    recognitionRef.current = recognition;
    setIsListening(true);
    recognition.start();
  };

  return (
    <div className="chat-workspace">
      <aside className={`chat-sidebar ${sidebarOpen ? 'open' : ''}`}>
        <button className="new-chat-btn" onClick={handleNewConversation}>
          <MessageSquarePlus size={17} />
          New Conversation
        </button>

        <div>
          <div className="sidebar-section-title">Conversation History</div>
          <div className="session-list">
            {sessions.length === 0 ? (
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', padding: '6px 4px' }}>
                No conversations yet. Send a message to begin.
              </div>
            ) : (
              sessions.map((s) => (
                <div
                  key={s.id}
                  role="button"
                  tabIndex={0}
                  className={`session-item ${s.id === activeSessionId ? 'active' : ''}`}
                  onClick={() => {
                    setActiveSessionId(s.id);
                    setSidebarOpen(false);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      setActiveSessionId(s.id);
                      setSidebarOpen(false);
                    }
                  }}
                >
                  <div className="session-meta">
                    <div className="session-title">{s.title || `Session #${s.id}`}</div>
                    <div className="session-sub">
                      {s.message_count} messages · {s.status}
                    </div>
                  </div>
                  <button
                    className="session-delete-btn"
                    title="Delete conversation"
                    onClick={(e) => handleDeleteSession(e, s.id)}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        <div>
          <div className="sidebar-section-title">Quick Support Topics</div>
          <div className="topic-chips">
            {STARTER_PROMPTS.slice(0, 5).map((item) => (
              <button
                key={item.category}
                className="topic-chip-btn"
                onClick={() => {
                  handleSend(item.question);
                  setSidebarOpen(false);
                }}
              >
                <strong>{item.category}</strong>
                <div style={{ marginTop: 2, opacity: 0.85 }}>{item.question}</div>
              </button>
            ))}
          </div>
        </div>
      </aside>

      <section className="chat-main">
        <header className="chat-topbar">
          <div className="chat-topbar-left">
            <button
              className="mobile-menu-btn"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Toggle conversation sidebar"
            >
              {sidebarOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
            <div>
              <h2>Internship Support Assistant</h2>
              <div className="chat-topbar-sub">
                {health?.ai_mode === 'gemini'
                  ? 'Gemini AI + Support Knowledge Base (RAG) active'
                  : 'Local FAQ Knowledge Base + Smart Fallback active'}
              </div>
            </div>
          </div>

          <div className="chat-topbar-actions">
            <button
              className={`action-btn ${ttsEnabled ? 'active' : ''}`}
              onClick={() => setTtsEnabled((v) => !v)}
              title="Toggle voice read-aloud for bot replies"
            >
              {ttsEnabled ? <Volume2 size={15} /> : <VolumeX size={15} />}
              <span className="hide-sm">{ttsEnabled ? 'Voice On' : 'Voice Off'}</span>
            </button>
            <button
              className="action-btn danger"
              onClick={handleClearChat}
              disabled={messages.length === 0 || isLoading}
              title="Clear messages in this conversation"
            >
              <RotateCcw size={15} />
              Clear Chat
            </button>
          </div>
        </header>

        <div className="chat-messages">
          {isLoadingHistory ? (
            <div className="empty-state">
              <p>Loading conversation history...</p>
            </div>
          ) : messages.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">
                <Bot size={28} />
              </div>
              <h3>How can we help with your internship today?</h3>
              <p>
                Ask about account activation, password resets, task uploads, certificates,
                or Telegram support. Responses clearly show whether they come from{' '}
                <strong>Gemini AI</strong>, the <strong>FAQ Knowledge Base</strong>, or{' '}
                <strong>Smart Fallback</strong>.
              </p>
              <div className="starter-grid">
                {STARTER_PROMPTS.map((item) => (
                  <button
                    key={item.question}
                    className="starter-card"
                    onClick={() => handleSend(item.question)}
                  >
                    <span className="starter-cat">{item.category}</span>
                    <span className="starter-q">{item.question}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg, index) => {
              const isUser = msg.sender_type === 'user';
              const isLastBot = !isUser && index === messages.length - 1;
              return (
                <div key={msg.id} className={`message-row ${isUser ? 'user' : 'bot'}`}>
                  <div className={`avatar ${isUser ? 'user' : 'bot'}`}>
                    {isUser ? <User size={17} /> : <Bot size={17} />}
                  </div>
                  <div className="bubble-col">
                    <div className="message-bubble">{msg.content}</div>
                    <div className="message-meta">
                      {!isUser && renderSourceBadge(msg.response_source)}
                      {!isUser && msg.intent_detected && (
                        <span className="intent-tag">Intent: {msg.intent_detected}</span>
                      )}
                      {!isUser && typeof msg.confidence === 'number' && msg.response_source === 'faq' && (
                        <span>Match: {Math.round(msg.confidence * 100)}%</span>
                      )}
                      <span>
                        {new Date(msg.created_at).toLocaleTimeString([], {
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </span>
                      {!isUser && typeof msg.id === 'number' && (
                        <span className="feedback-actions">
                          <button
                            className={`feedback-btn ${feedbackGiven[msg.id] === 5 ? 'selected' : ''}`}
                            onClick={() => handleFeedback(msg.id, 5)}
                            title="Helpful"
                          >
                            <ThumbsUp size={12} />
                          </button>
                          <button
                            className={`feedback-btn ${feedbackGiven[msg.id] === 1 ? 'selected' : ''}`}
                            onClick={() => handleFeedback(msg.id, 1)}
                            title="Needs improvement"
                          >
                            <ThumbsDown size={12} />
                          </button>
                        </span>
                      )}
                    </div>

                    {isLastBot && suggestions.length > 0 && (
                      <div className="suggestions-row">
                        {suggestions.map((q) => (
                          <button
                            key={q}
                            className="suggestion-pill"
                            onClick={() => handleSend(q)}
                          >
                            {q}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              );
            })
          )}

          {isLoading && (
            <div className="message-row bot">
              <div className="avatar bot">
                <Bot size={17} />
              </div>
              <div className="typing-indicator" aria-label="Assistant is typing">
                <span className="typing-dot" />
                <span className="typing-dot" />
                <span className="typing-dot" />
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {errorMsg && (
          <div className="error-banner" role="alert">
            <div className="error-banner-left">
              <AlertCircle size={16} />
              <span>{errorMsg}</span>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              {lastFailedMessage && (
                <button
                  className="action-btn"
                  onClick={() => handleSend(lastFailedMessage)}
                >
                  Retry
                </button>
              )}
              <button
                className="session-delete-btn"
                onClick={() => setErrorMsg('')}
                aria-label="Dismiss error"
              >
                <X size={15} />
              </button>
            </div>
          </div>
        )}

        <form
          className="chat-composer"
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
        >
          <div className="composer-box">
            <button
              type="button"
              className={`composer-icon-btn ${isListening ? 'recording' : ''}`}
              onClick={toggleVoiceInput}
              title={isListening ? 'Stop listening' : 'Voice input'}
            >
              {isListening ? <MicOff size={17} /> : <Mic size={17} />}
            </button>
            <textarea
              className="composer-textarea"
              rows={1}
              placeholder="Ask about accounts, login issues, task uploads, certificates, or type 'escalate to human'..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              disabled={isLoading}
            />
            <button
              type="submit"
              className="composer-send-btn"
              disabled={isLoading || !input.trim()}
            >
              <Send size={15} />
              Send
            </button>
          </div>
          <div className="composer-hint">
            <span>Press Enter to send · Shift+Enter for new line</span>
            <span>{input.length} / 2000</span>
          </div>
        </form>
      </section>
    </div>
  );
};

export default SupportChat;
