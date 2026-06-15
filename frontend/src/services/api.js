import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

export const sendChatMessage = async (message, platformId, platform = 'web') => {
  try {
    const response = await axios.post(`${API_BASE_URL}/chat/webhook`, {
      user_id: 0, // Backend uses platform_id to look up or create
      platform: platform,
      platform_id: platformId,
      message: message
    });
    return response.data;
  } catch (error) {
    console.error("Error sending chat message:", error);
    throw error;
  }
};

export const getDashboardStats = async () => {
  // Placeholder for analytics API
  return {
    totalQueries: 12403,
    activeUsers: 842,
    deflectionRate: 94
  };
};
