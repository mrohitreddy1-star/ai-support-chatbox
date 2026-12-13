import React, { useEffect, useState } from 'react';
import {
  BarChart3,
  BookOpen,
  Bot,
  MessageSquare,
} from 'lucide-react';
import {
  BrowserRouter as Router,
  NavLink,
  Route,
  Routes,
  useLocation,
} from 'react-router-dom';
import ChatWidget from './components/ChatWidget';
import Dashboard from './pages/Dashboard';
import KnowledgeBase from './pages/KnowledgeBase';
import SupportChat from './pages/SupportChat';
import { getHealthStatus } from './services/api';

function AppContent() {
  const location = useLocation();
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(false);

  useEffect(() => {
    let active = true;
    const fetchHealth = async () => {
      try {
        const data = await getHealthStatus();
        if (active) {
          setHealth(data);
          setHealthError(false);
        }
      } catch {
        if (active) setHealthError(true);
      }
    };
    fetchHealth();
    const interval = setInterval(fetchHealth, 30000);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, []);

  const showFloatingWidget = location.pathname !== '/';

  return (
    <div className="app-shell">
      <header className="top-nav">
        <div className="brand-group">
          <div className="brand-logo">
            <Bot size={20} />
          </div>
          <div>
            <div className="brand-title">Cloud Counselage — AI Support</div>
            <div className="brand-subtitle">Internship Support Chatbot Portal</div>
          </div>
        </div>

        <nav className="nav-links" aria-label="Main navigation">
          <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <MessageSquare size={16} />
            Support Chat
          </NavLink>
          <NavLink to="/knowledge-base" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <BookOpen size={16} />
            Knowledge Base
          </NavLink>
          <NavLink to="/dashboard" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <BarChart3 size={16} />
            Analytics & Telegram
          </NavLink>
        </nav>

        <div className="status-pill" title="Live backend and AI status">
          <span
            className={`status-dot ${
              healthError
                ? 'offline'
                : health?.ai_mode === 'gemini'
                ? 'online'
                : 'fallback'
            }`}
          />
          {healthError
            ? 'Backend Offline'
            : health?.ai_mode === 'gemini'
            ? 'Gemini AI Active'
            : 'Local FAQ Mode'}
        </div>
      </header>

      <main className="main-viewport">
        <Routes>
          <Route path="/" element={<SupportChat health={health} />} />
          <Route path="/knowledge-base" element={<KnowledgeBase />} />
          <Route path="/dashboard" element={<Dashboard />} />
        </Routes>
      </main>

      {showFloatingWidget && <ChatWidget />}
    </div>
  );
}

function App() {
  return (
    <Router>
      <AppContent />
    </Router>
  );
}

export default App;
