const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? 'http://localhost:8000' : '/api');

async function parseError(response, fallbackMessage) {
  try {
    const data = await response.json();
    if (data?.detail) return String(data.detail);
  } catch {
    // ignore JSON parse errors on non-JSON error responses
  }
  return fallbackMessage;
}

export const ChatService = {
  async getHealth() {
    const response = await fetch(`${API_BASE_URL}/health`);
    if (!response.ok) {
      throw new Error(await parseError(response, 'Health check failed'));
    }
    return await response.json();
  },

  async sendMessage(message, conversationId = null, enableTools = true) {
    const response = await fetch(`${API_BASE_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        enable_tools: enableTools,
        stream: false,
      }),
    });
    if (!response.ok) {
      throw new Error(await parseError(response, 'API request failed'));
    }
    return await response.json();
  },

  async listHistory(limit = 10) {
    const response = await fetch(`${API_BASE_URL}/memory/conversations?limit=${limit}`);
    if (!response.ok) {
      throw new Error(await parseError(response, 'Failed to fetch history'));
    }
    return await response.json();
  },

  async getConversation(conversationId) {
    const response = await fetch(`${API_BASE_URL}/memory/conversations/${conversationId}`);
    if (!response.ok) {
      throw new Error(await parseError(response, 'Failed to load conversation'));
    }
    return await response.json();
  },

  async getTools() {
    const response = await fetch(`${API_BASE_URL}/tools`);
    if (!response.ok) {
      throw new Error(await parseError(response, 'Failed to fetch tools'));
    }
    return await response.json();
  },

  async startNewConversation(title = null) {
    const response = await fetch(`${API_BASE_URL}/memory/conversations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(title ? { title } : {}),
    });
    if (!response.ok) {
      throw new Error(await parseError(response, 'Failed to start conversation'));
    }
    const data = await response.json();
    return data.id;
  },
};
