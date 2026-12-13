import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BookOpen,
  Bot,
  MessageSquare,
  RefreshCw,
  Send,
  Star,
  Users,
} from 'lucide-react';
import {
  extractErrorMessage,
  getAnalyticsStats,
  simulateTelegramUpdate,
} from '../services/api';
import './Dashboard.css';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Telegram webhook tester
  const [tgText, setTgText] = useState('I forgot my password, how do I reset it?');
  const [tgReply, setTgReply] = useState(null);
  const [tgLoading, setTgLoading] = useState(false);

  const loadStats = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await getAnalyticsStats();
      setStats(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch live analytics.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  const handleTelegramTest = async (e) => {
    e.preventDefault();
    if (!tgText.trim()) return;
    setTgLoading(true);
    setError('');
    try {
      const res = await simulateTelegramUpdate({ text: tgText.trim() });
      setTgReply(res);
      await loadStats();
    } catch (err) {
      setError(extractErrorMessage(err, 'Telegram webhook simulation failed.'));
    } finally {
      setTgLoading(false);
    }
  };

  const renderBreakdown = (obj) => {
    const entries = Object.entries(obj || {});
    if (entries.length === 0) {
      return <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>No data recorded yet.</div>;
    }
    const maxVal = Math.max(...entries.map(([, v]) => v), 1);
    return (
      <div className="breakdown-list">
        {entries.map(([key, count]) => (
          <div key={key} className="breakdown-row">
            <div className="breakdown-label">
              <span style={{ textTransform: 'capitalize' }}>{key}</span>
              <strong>{count}</strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${Math.round((count / maxVal) * 100)}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    );
  };

  return (
    <div className="dashboard-page">
      <div className="dash-header">
        <div>
          <h1>Analytics & Multi-Channel Operations</h1>
          <p>Live database metrics from Web Chat and Telegram Bot webhook interactions.</p>
        </div>
        <button className="action-btn" onClick={loadStats} disabled={loading}>
          <RefreshCw size={15} /> Refresh Metrics
        </button>
      </div>

      {error && (
        <div className="error-banner" style={{ margin: 0 }}>
          <span>{error}</span>
        </div>
      )}

      {loading && !stats ? (
        <div style={{ color: 'var(--text-secondary)' }}>Loading analytics...</div>
      ) : (
        stats && (
          <>
            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-header">
                  <span>Total Student Queries</span>
                  <MessageSquare size={18} color="var(--accent-primary)" />
                </div>
                <div className="stat-value">{stats.total_queries}</div>
                <div className="stat-sub">{stats.total_sessions} total chat sessions</div>
              </div>

              <div className="stat-card">
                <div className="stat-header">
                  <span>Active Users</span>
                  <Users size={18} color="var(--accent-secondary)" />
                </div>
                <div className="stat-value">{stats.active_users}</div>
                <div className="stat-sub">{stats.total_faqs} FAQs in Knowledge Base</div>
              </div>

              <div className="stat-card">
                <div className="stat-header">
                  <span>Automated Resolution</span>
                  <Activity size={18} color="var(--success)" />
                </div>
                <div className="stat-value">{stats.deflection_rate}%</div>
                <div className="stat-sub">
                  Mode: {stats.ai_mode === 'gemini' ? 'Gemini AI + FAQ' : 'Local FAQ Fallback'}
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-header">
                  <span>Pending Escalations</span>
                  <AlertTriangle size={18} color="var(--warning)" />
                </div>
                <div className="stat-value">{stats.pending_escalations}</div>
                <div className="stat-sub">
                  Avg Rating: {stats.avg_rating !== null ? `${stats.avg_rating} / 5` : 'No ratings yet'}
                </div>
              </div>
            </div>

            <div className="dash-two-col">
              <div className="dash-panel">
                <h3>
                  <Bot size={17} /> Response Source Breakdown
                </h3>
                {renderBreakdown(stats.source_breakdown)}
              </div>

              <div className="dash-panel">
                <h3>
                  <BookOpen size={17} /> Detected Intent Distribution
                </h3>
                {renderBreakdown(stats.intent_breakdown)}
              </div>
            </div>

            <div className="dash-two-col">
              <div className="dash-panel">
                <h3>
                  <Star size={17} /> Telegram Webhook Simulator
                </h3>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                  Test the live <code>POST /api/v1/telegram/webhook</code> endpoint using the exact
                  JSON schema sent by Telegram BotFather webhooks.
                </p>
                <form onSubmit={handleTelegramTest} style={{ display: 'flex', gap: 8 }}>
                  <input
                    className="field-input"
                    value={tgText}
                    onChange={(e) => setTgText(e.target.value)}
                    placeholder="Simulate incoming Telegram message..."
                  />
                  <button type="submit" className="primary-btn" disabled={tgLoading}>
                    <Send size={15} /> {tgLoading ? 'Sending...' : 'Simulate'}
                  </button>
                </form>
                {tgReply && (
                  <div className="telegram-result">
                    <div>
                      <strong>Source:</strong> {tgReply.response_source} ·{' '}
                      <strong>Intent:</strong> {tgReply.intent} ·{' '}
                      <strong>Session:</strong> #{tgReply.session_id}
                    </div>
                    <div style={{ marginTop: 8 }}>{tgReply.reply}</div>
                  </div>
                )}
              </div>

              <div className="dash-panel">
                <h3>
                  <AlertTriangle size={17} /> Recent Human Escalations
                </h3>
                {stats.recent_escalations.length === 0 ? (
                  <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>
                    No escalations logged yet. Type &quot;escalate to human&quot; in chat to test.
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {stats.recent_escalations.map((esc) => (
                      <div key={esc.id} className="escalation-item">
                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                          <strong>Session #{esc.session_id}</strong>
                          <span style={{ color: 'var(--warning)', textTransform: 'uppercase', fontSize: 11 }}>
                            {esc.status}
                          </span>
                        </div>
                        <div style={{ color: 'var(--text-secondary)' }}>{esc.reason}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
};

export default Dashboard;
