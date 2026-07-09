import { useMutation } from '@tanstack/react-query';
import { uploadApi } from '../api/upload';
import { apiClient } from '../api/client';

export const useResearch = () => {
  const uploadDocMutation = useMutation({
    mutationFn: ({ workspaceId, file }: { workspaceId: string; file: File }) =>
      uploadApi.uploadDocument(workspaceId, file),
  });

  const researchMutation = useMutation({
    mutationFn: async ({ query, workspaceId, taskType }: { query: string; workspaceId: string; taskType?: string }) => {
      const response = await apiClient.post('/research', {
        query,
        workspace_id: workspaceId,
        task_type: taskType,
      });
      return response.data;
    },
  });

  return {
    uploadDoc: uploadDocMutation.mutateAsync,
    isUploading: uploadDocMutation.isPending,
    runResearch: researchMutation.mutateAsync,
    isResearching: researchMutation.isPending,
    researchResult: researchMutation.data,
  };
};
