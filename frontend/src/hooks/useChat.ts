import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { chatApi } from '../api/chat';

export const useChat = (workspaceId?: string) => {
  const queryClient = useQueryClient();

  const sessionsQuery = useQuery({
    queryKey: ['sessions', workspaceId],
    queryFn: () => chatApi.listSessions(workspaceId || ''),
    enabled: !!workspaceId,
  });

  const createSessionMutation = useMutation({
    mutationFn: ({ workspaceId, title }: { workspaceId: string; title: string }) =>
      chatApi.createSession(workspaceId, title),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions', workspaceId] });
    },
  });

  const deleteSessionMutation = useMutation({
    mutationFn: (sessionId: string) => chatApi.deleteSession(sessionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions', workspaceId] });
    },
  });

  return {
    sessions: sessionsQuery.data || [],
    isLoadingSessions: sessionsQuery.isLoading,
    createSession: createSessionMutation.mutateAsync,
    deleteSession: deleteSessionMutation.mutateAsync,
  };
};
