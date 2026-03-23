
const API_BASE_URL = 'http://localhost:8000';

export const ChatService = {
    async sendMessage(message, conversationId = null, enableTools = true) {
        const response = await fetch(`${API_BASE_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                conversation_id: conversationId,
                enable_tools: enableTools,
                stream: false
            })
        });
        if (!response.ok) throw new Error('API request failed');
        return await response.json();
    },

    async listHistory(limit = 10) {
        const response = await fetch(`${API_BASE_URL}/memory/conversations?limit=${limit}`);
        if (!response.ok) throw new Error('Failed to fetch history');
        return await response.json();
    },

    async getTools() {
        const response = await fetch(`${API_BASE_URL}/tools`);
        if (!response.ok) throw new Error('Failed to fetch tools');
        return await response.json();
    },

    async startNewConversation() {
        const response = await fetch(`${API_BASE_URL}/memory/conversations`, {
            method: 'POST'
        });
        if (!response.ok) throw new Error('Failed to start conversation');
        const data = await response.json();
        return data.id;
    }
};
