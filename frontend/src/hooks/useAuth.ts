import { useAuth as useAuthContext } from '../lib/AuthContext';

export const useAuth = () => {
  return useAuthContext();
};
