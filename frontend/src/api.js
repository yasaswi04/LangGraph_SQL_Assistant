/**
 * API client for SQL Assistant backend
 */

const API_BASE = 'http://localhost:8000';

class ApiClient {
  async request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Request failed' }));
        throw new Error(error.detail || `HTTP ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  // Health
  async healthCheck() {
    return this.request('/health');
  }

  // Conversations
  async createConversation(userId = null) {
    return this.request('/conversations', {
      method: 'POST',
      body: JSON.stringify({ user_id: userId }),
    });
  }

  async listConversations(limit = 50) {
    return this.request(`/conversations?limit=${limit}`);
  }

  async getConversation(conversationId) {
    return this.request(`/conversations/${conversationId}`);
  }

  async deleteConversation(conversationId) {
    return this.request(`/conversations/${conversationId}`, {
      method: 'DELETE',
    });
  }

  // Queries
  async sendQuery(query, conversationId = null) {
    return this.request('/query', {
      method: 'POST',
      body: JSON.stringify({
        query,
        conversation_id: conversationId,
      }),
    });
  }

  async executeSQL(sql) {
    return this.request('/sql/execute', {
      method: 'POST',
      body: JSON.stringify({ sql }),
    });
  }

  // Traces
  async getTrace(traceId) {
    return this.request(`/traces/${traceId}`);
  }

  async getConversationTraces(conversationId) {
    return this.request(`/conversations/${conversationId}/traces`);
  }

  async getToolStats(conversationId = null) {
    const params = conversationId ? `?conversation_id=${conversationId}` : '';
    return this.request(`/stats/tools${params}`);
  }

  // Metadata
  async getTables() {
    return this.request('/tables');
  }

  async getTableMetadata(tableName) {
    return this.request(`/tables/${tableName}`);
  }

  async getAllMetadata() {
    return this.request('/metadata');
  }
}

export const api = new ApiClient();
export default api;
