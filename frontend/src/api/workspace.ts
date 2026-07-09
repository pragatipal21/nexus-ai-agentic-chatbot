import { apiClient } from './client';
import type { Workspace } from './types';

export const workspaceApi = {
  list: async (): Promise<Workspace[]> => {
    const response = await apiClient.get<Workspace[]>('/workspaces/');
    return response.data;
  },

  create: async (name: string, type: string = 'general'): Promise<Workspace> => {
    const response = await apiClient.post<Workspace>('/workspaces/', { name, type });
    return response.data;
  },

  update: async (id: string, name: string, type: string): Promise<Workspace> => {
    const response = await apiClient.put<Workspace>(`/workspaces/${id}`, { name, type });
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/workspaces/${id}`);
  },
};
