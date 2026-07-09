import { useMutation } from '@tanstack/react-query';
import { uploadApi } from '../api/upload';

export const useResume = () => {
  const analyzeMutation = useMutation({
    mutationFn: ({ file, jdText }: { file: File; jdText?: string }) =>
      uploadApi.uploadResume(file, jdText),
  });

  return {
    analyzeResume: analyzeMutation.mutateAsync,
    isAnalyzing: analyzeMutation.isPending,
    analysisResult: analyzeMutation.data,
    error: analyzeMutation.error,
  };
};
