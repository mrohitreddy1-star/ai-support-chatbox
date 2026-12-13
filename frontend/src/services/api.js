import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 25000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export function extractErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (!error) return fallback;
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join(', ');
  }
  if (error.message === 'Network Error') {
    return 'Unable to reach the support backend. Please check that the FastAPI server is running.';
  }
  return error.message || fallback;
}

export async function getHealthStatus() {
  const res = await axios.get('/health', { timeout: 5000 });
  return res.data;
}

export async function sendChatMessage({
  message,
  platformId = 'web-guest',
  sessionId = null,
  platform = 'web',
}) {
  const payload = {
    platform_id: platformId,
    platform,
    message,
  };
  if (sessionId !== null && sessionId !== undefined) {
    payload.session_id = sessionId;
  }
  const res = await apiClient.post('/chat/webhook', payload);
  return res.data;
}

export async function listChatSessions(platformId = null) {
  const params = platformId ? { platform_id: platformId } : {};
  const res = await apiClient.get('/chat/sessions', { params });
  return res.data;
}

export async function createChatSession(platformId = 'web-guest', title = 'New Support Conversation') {
  const res = await apiClient.post('/chat/sessions', null, {
    params: { platform_id: platformId, platform: 'web', title },
  });
  return res.data;
}

export async function getSessionMessages(sessionId) {
  const res = await apiClient.get(`/chat/sessions/${sessionId}/messages`);
  return res.data;
}

export async function clearSessionMessages(sessionId) {
  const res = await apiClient.delete(`/chat/sessions/${sessionId}/messages`);
  return res.data;
}

export async function deleteChatSession(sessionId) {
  const res = await apiClient.delete(`/chat/sessions/${sessionId}`);
  return res.data;
}

export async function submitFeedback({ sessionId, messageId = null, rating, comments = '' }) {
  const res = await apiClient.post('/chat/feedback', {
    session_id: sessionId,
    message_id: messageId,
    rating,
    comments: comments || null,
  });
  return res.data;
}

export async function getFaqs({ category = 'All', search = '' } = {}) {
  const params = {};
  if (category && category !== 'All') params.category = category;
  if (search && search.trim()) params.search = search.trim();
  const res = await apiClient.get('/faq/', { params });
  return res.data;
}

export async function getFaqCategories() {
  const res = await apiClient.get('/faq/categories');
  return res.data;
}

export async function adminLogin(username, password) {
  const res = await apiClient.post('/auth/admin-login', { username, password });
  return res.data;
}

export async function createFaq(faqData, token) {
  const res = await apiClient.post('/faq/', faqData, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return res.data;
}

export async function deleteFaq(faqId, token) {
  const res = await apiClient.delete(`/faq/${faqId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return res.data;
}

export async function getAnalyticsStats() {
  const res = await apiClient.get('/analytics/stats');
  return res.data;
}

export async function simulateTelegramUpdate({ text, firstName = 'Student', chatId = 99001 }) {
  const res = await apiClient.post('/telegram/webhook', {
    update_id: Date.now(),
    message: {
      message_id: Math.floor(Math.random() * 10000),
      from: { id: chatId, first_name: firstName },
      chat: { id: chatId, type: 'private' },
      text,
    },
  });
  return res.data;
}
