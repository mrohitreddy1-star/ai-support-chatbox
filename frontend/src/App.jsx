import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import ChatWidget from './components/ChatWidget';

function App() {
  return (
    <Router>
      <div className="app-container">
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard/*" element={<Dashboard />} />
        </Routes>
        
        {/* Floating Web Chat Widget for testing/simulation */}
        <ChatWidget />
      </div>
    </Router>
  );
}

export default App;
