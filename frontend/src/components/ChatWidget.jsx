import React, { useState } from 'react';
import { MessageCircle, X, Send } from 'lucide-react';
import { extractErrorMessage, sendChatMessage } from '../services/api';
import './ChatWidget.css';

const ChatWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([
    {
      text: "Hi! I'm the Cloud Counselage Support Assistant. Ask any question below.",
      sender: 'bot',
      source: 'fallback',
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    setMessages((prev) => [...prev, { text: trimmed, sender: 'user' }]);
    setInput('');
    setLoading(true);

    try {
      const res = await sendChatMessage({
        message: trimmed,
        platformId: 'web-widget-user',
        sessionId,
        platform: 'web',
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          text: res.bot_message.content,
          sender: 'bot',
          source: res.response_source,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          text: extractErrorMessage(err, 'Unable to reach chatbot API.'),
          sender: 'bot',
          source: 'fallback',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-widget-container">
      {isOpen ? (
        <div className="card-panel chat-window">
          <div className="chat-header">
            <h3>Quick Support</h3>
            <button onClick={() => setIsOpen(false)} className="icon-btn" aria-label="Close quick chat">
              <X size={20} />
            </button>
          </div>
          <div className="chat-body">
            {messages.map((msg, idx) => (
              <div key={idx} className={`message-bubble-mini ${msg.sender}`}>
                <div>{msg.text}</div>
                {msg.sender === 'bot' && msg.source && (
                  <div style={{ fontSize: 10, opacity: 0.7, marginTop: 4 }}>
                    Source: {msg.source.toUpperCase()}
                  </div>
                )}
              </div>
            ))}
            {loading && <div className="message-bubble-mini bot">Thinking...</div>}
          </div>
          <div className="chat-footer">
            <input
              type="text"
              placeholder="Type your message..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              disabled={loading}
            />
            <button onClick={handleSend} className="send-btn" disabled={loading || !input.trim()}>
              <Send size={18} />
            </button>
          </div>
        </div>
      ) : (
        <button
          className="chat-toggle-btn"
          onClick={() => setIsOpen(true)}
          aria-label="Open quick support chat"
        >
          <MessageCircle size={26} />
        </button>
      )}
    </div>
  );
};

export default ChatWidget;
