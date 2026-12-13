import React, { useEffect, useState } from 'react';
import { Lock, Plus, Search, ShieldCheck, Trash2 } from 'lucide-react';
import {
  adminLogin,
  createFaq,
  deleteFaq,
  extractErrorMessage,
  getFaqCategories,
  getFaqs,
} from '../services/api';
import './KnowledgeBase.css';

const KnowledgeBase = () => {
  const [faqs, setFaqs] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Admin state
  const [showAdmin, setShowAdmin] = useState(false);
  const [adminToken, setAdminToken] = useState(() => localStorage.getItem('cc_admin_token') || '');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [newFaq, setNewFaq] = useState({
    question: '',
    answer: '',
    category: 'General Enquiries',
    keywords: '',
  });
  const [statusNote, setStatusNote] = useState('');

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [faqList, catList] = await Promise.all([
        getFaqs({ category: selectedCategory, search }),
        getFaqCategories(),
      ]);
      setFaqs(faqList);
      setCategories(catList);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load knowledge base.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(loadData, 200);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedCategory, search]);

  const handleAdminLogin = async (e) => {
    e.preventDefault();
    setError('');
    setStatusNote('');
    try {
      const res = await adminLogin(username, password);
      localStorage.setItem('cc_admin_token', res.access_token);
      setAdminToken(res.access_token);
      setStatusNote('Signed in as Admin. You can now add or delete FAQs.');
    } catch (err) {
      setError(extractErrorMessage(err, 'Admin login failed.'));
    }
  };

  const handleAddFaq = async (e) => {
    e.preventDefault();
    if (!newFaq.question.trim() || !newFaq.answer.trim()) {
      setError('Question and answer are required.');
      return;
    }
    setError('');
    setStatusNote('');
    try {
      await createFaq(newFaq, adminToken);
      setNewFaq({
        question: '',
        answer: '',
        category: 'General Enquiries',
        keywords: '',
      });
      setStatusNote('FAQ added to knowledge base.');
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to add FAQ.'));
    }
  };

  const handleDeleteFaq = async (id) => {
    setError('');
    try {
      await deleteFaq(id, adminToken);
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to delete FAQ.'));
    }
  };

  return (
    <div className="kb-page">
      <div className="kb-header">
        <div>
          <h1>Support Knowledge Base</h1>
          <p>
            Structured FAQ entries used for local semantic retrieval and Gemini RAG grounding.
            Demonstration entries are labeled clearly.
          </p>
        </div>
        <button className="action-btn" onClick={() => setShowAdmin((v) => !v)}>
          <Lock size={15} />
          {showAdmin ? 'Hide Admin Manager' : 'Manage FAQs (Admin)'}
        </button>
      </div>

      {showAdmin && (
        <div className="admin-panel">
          {!adminToken ? (
            <form onSubmit={handleAdminLogin} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600 }}>
                <ShieldCheck size={17} /> Admin JWT Login
              </div>
              <div className="admin-form-grid">
                <input
                  className="field-input"
                  placeholder="Username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                />
                <input
                  className="field-input"
                  type="password"
                  placeholder="Password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button type="submit" className="primary-btn">Sign In</button>
              </div>
            </form>
          ) : (
            <form onSubmit={handleAddFaq} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <strong>Add New Knowledge Base Entry</strong>
                <button
                  type="button"
                  className="action-btn"
                  onClick={() => {
                    localStorage.removeItem('cc_admin_token');
                    setAdminToken('');
                  }}
                >
                  Sign Out
                </button>
              </div>
              <div className="admin-form-grid">
                <input
                  className="field-input"
                  placeholder="Support Question"
                  value={newFaq.question}
                  onChange={(e) => setNewFaq({ ...newFaq, question: e.target.value })}
                />
                <select
                  className="field-input"
                  value={newFaq.category}
                  onChange={(e) => setNewFaq({ ...newFaq, category: e.target.value })}
                >
                  <option>Account Support</option>
                  <option>Login Problems</option>
                  <option>Technical Issues</option>
                  <option>General Enquiries</option>
                  <option>Product & Program Information</option>
                  <option>Troubleshooting</option>
                </select>
                <input
                  className="field-input"
                  placeholder="Keywords (comma or space separated)"
                  value={newFaq.keywords}
                  onChange={(e) => setNewFaq({ ...newFaq, keywords: e.target.value })}
                />
              </div>
              <textarea
                className="field-input"
                rows={3}
                placeholder="Support Answer"
                value={newFaq.answer}
                onChange={(e) => setNewFaq({ ...newFaq, answer: e.target.value })}
              />
              <div>
                <button type="submit" className="primary-btn">
                  <Plus size={16} /> Add FAQ Entry
                </button>
              </div>
            </form>
          )}
          {statusNote && (
            <div style={{ fontSize: 13, color: 'var(--success)' }}>{statusNote}</div>
          )}
        </div>
      )}

      {error && (
        <div className="error-banner" style={{ margin: 0 }}>
          <span>{error}</span>
        </div>
      )}

      <div className="kb-controls">
        <div className="search-box">
          <Search size={17} color="var(--text-muted)" />
          <input
            type="text"
            placeholder="Search support questions, keywords, or solutions..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="category-pills">
        <button
          className={`cat-pill ${selectedCategory === 'All' ? 'active' : ''}`}
          onClick={() => setSelectedCategory('All')}
        >
          All Categories
        </button>
        {categories.map((c) => (
          <button
            key={c.category}
            className={`cat-pill ${selectedCategory === c.category ? 'active' : ''}`}
            onClick={() => setSelectedCategory(c.category)}
          >
            {c.category} ({c.count})
          </button>
        ))}
      </div>

      {loading ? (
        <div style={{ color: 'var(--text-secondary)', padding: '24px 0' }}>
          Loading support knowledge base...
        </div>
      ) : faqs.length === 0 ? (
        <div className="faq-card">
          <h3>No matching FAQ entries found</h3>
          <p>Try clearing your search term or selecting All Categories.</p>
        </div>
      ) : (
        <div className="faq-grid">
          {faqs.map((item) => (
            <article key={item.id} className="faq-card">
              <div className="faq-card-top">
                <span className="faq-cat-badge">{item.category}</span>
                {adminToken && (
                  <button
                    className="session-delete-btn"
                    title="Delete FAQ"
                    onClick={() => handleDeleteFaq(item.id)}
                  >
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
              <h3>{item.question}</h3>
              <p>{item.answer}</p>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};

export default KnowledgeBase;
