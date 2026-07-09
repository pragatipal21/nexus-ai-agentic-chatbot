import { apiClient } from './client';
import type { ChatSession, Message } from './types';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const chatApi = {
  listSessions: async (workspaceId: string): Promise<ChatSession[]> => {
    const response = await apiClient.get<ChatSession[]>(`/sessions?workspace_id=${workspaceId}`);
    return response.data;
  },

  createSession: async (workspaceId: string, title: string = 'New Chat'): Promise<ChatSession> => {
    const response = await apiClient.post<ChatSession>('/sessions', {
      workspace_id: workspaceId,
      title,
    });
    return response.data;
  },

  deleteSession: async (sessionId: string): Promise<void> => {
    await apiClient.delete(`/sessions/${sessionId}`);
  },

  getMessages: async (sessionId: string): Promise<Message[]> => {
    const response = await apiClient.get<Message[]>(`/sessions/${sessionId}/messages`);
    return response.data;
  },

  postChatNonStream: async (message: string, workspaceId: string): Promise<any> => {
    const response = await apiClient.post('/sessions/chat', {
      message,
      workspace_id: workspaceId,
    });
    return response.data;
  },

  streamChatUrl: (sessionId: string): string => {
    return `${API_URL}/api/v1/sessions/${sessionId}/chat/stream`;
  },
};
