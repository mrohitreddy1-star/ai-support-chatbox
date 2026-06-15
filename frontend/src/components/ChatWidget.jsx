import React, { useState } from 'react';
import { MessageCircle, X, Send } from 'lucide-react';
import './ChatWidget.css';

const ChatWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([{ text: "Hi! I'm your AI Support Assistant. How can I help?", sender: "bot" }]);
  const [input, setInput] = useState("");

  const handleSend = () => {
    if (!input.trim()) return;
    setMessages([...messages, { text: input, sender: "user" }]);
    setInput("");
    
    // Simulate API delay
    setTimeout(() => {
      setMessages(prev => [...prev, { text: "I'm processing your request via the LangChain+Gemini pipeline.", sender: "bot" }]);
    }, 1000);
  };

  return (
    <div className="chat-widget-container">
      {isOpen ? (
        <div className="glass-panel chat-window animate-fade-in">
          <div className="chat-header">
            <h3>AI Support</h3>
            <button onClick={() => setIsOpen(false)} className="icon-btn"><X size={20}/></button>
          </div>
          <div className="chat-body">
            {messages.map((msg, idx) => (
              <div key={idx} className={`message-bubble ${msg.sender}`}>
                {msg.text}
              </div>
            ))}
          </div>
          <div className="chat-footer">
            <input 
              type="text" 
              placeholder="Type your message..." 
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSend()}
            />
            <button onClick={handleSend} className="send-btn"><Send size={18}/></button>
          </div>
        </div>
      ) : (
        <button className="chat-toggle-btn animate-fade-in" onClick={() => setIsOpen(true)}>
          <MessageCircle size={28} />
        </button>
      )}
    </div>
  );
};

export default ChatWidget;
