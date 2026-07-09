import { apiClient } from './client';
import type { ResumeAnalysisResponse } from './types';

export const uploadApi = {
  uploadDocument: async (workspaceId: string, file: File): Promise<any> => {
    const formData = new FormData();
    formData.append('workspace_id', workspaceId);
    formData.append('file', file);
    const response = await apiClient.post('/documents/upload', formData, {
      headers: {
        'Content-Type': undefined,
      },
    });
    return response.data;
  },

  uploadResume: async (file: File, jdText: string = ''): Promise<ResumeAnalysisResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('jd_text', jdText);
    const response = await apiClient.post<ResumeAnalysisResponse>('/resume/upload', formData, {
      headers: {
        'Content-Type': undefined,
      },
    });
    return response.data;
  },
};
