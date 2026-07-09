import { apiClient } from './client';

export const exportApi = {
  exportChatHistory: async (sessionId: string, format: 'pdf' | 'docx' | 'md'): Promise<Blob> => {
    const response = await apiClient.get(`/sessions/${sessionId}/export?format=${format}`, {
      responseType: 'blob',
    });
    return response.data;
  },

  exportReport: async (format: 'pdf' | 'docx' | 'md'): Promise<Blob> => {
    const response = await apiClient.get(`/export/${format}`, {
      responseType: 'blob',
    });
    return response.data;
  },
};
export const triggerDownload = (blob: Blob, filename: string) => {
  const downloadUrl = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = downloadUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(downloadUrl);
};
