const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const exportConversation = (sessionId: string, format: 'pdf' | 'docx' | 'md') => {
  const token = localStorage.getItem('jwt_token');
  const url = `${API_URL}/api/v1/sessions/${sessionId}/export?format=${format}`;
  
  fetch(url, {
    headers: {
      "Authorization": `Bearer ${token}`
    }
  })
  .then(response => response.blob())
  .then(blob => {
    const downloadUrl = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = downloadUrl;
    a.download = `Workspace_Export_${sessionId}.${format}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(downloadUrl);
  })
  .catch(err => console.error("Export failed", err));
};
