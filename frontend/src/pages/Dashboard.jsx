import React from 'react';
import { Activity, MessageSquare, Users, Settings } from 'lucide-react';
import './Dashboard.css';

const StatCard = ({ title, value, icon: Icon, trend }) => (
  <div className="glass-panel stat-card animate-fade-in">
    <div className="stat-header">
      <span className="stat-title">{title}</span>
      <Icon className="stat-icon" size={20} />
    </div>
    <div className="stat-value">{value}</div>
    <div className={`stat-trend ${trend >= 0 ? 'positive' : 'negative'}`}>
      {trend >= 0 ? '+' : ''}{trend}% from last week
    </div>
  </div>
);

const Dashboard = () => {
  return (
    <div className="dashboard-layout">
      {/* Sidebar */}
      <aside className="glass-panel sidebar">
        <div className="logo">
          <h2>AI Support</h2>
        </div>
        <nav className="nav-menu">
          <a href="#" className="nav-item active"><Activity size={20} /> Overview</a>
          <a href="#" className="nav-item"><MessageSquare size={20} /> Active Chats</a>
          <a href="#" className="nav-item"><Users size={20} /> Users</a>
          <a href="#" className="nav-item"><Settings size={20} /> Settings</a>
        </nav>
      </aside>

      {/* Main Content */}
      <main className="main-content">
        <header className="topbar">
          <h1>Dashboard Overview</h1>
          <div className="admin-profile">Admin Profile</div>
        </header>

        <div className="stats-grid">
          <StatCard title="Total Queries" value="12,403" icon={MessageSquare} trend={12.5} />
          <StatCard title="Active Users" value="842" icon={Users} trend={5.2} />
          <StatCard title="AI Deflection Rate" value="94%" icon={Activity} trend={1.1} />
        </div>
        
        <div className="glass-panel charts-area">
          <h3>Real-time Platform Activity</h3>
          <div className="chart-placeholder">
            [ Interactive Chart Component Here ]
          </div>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
