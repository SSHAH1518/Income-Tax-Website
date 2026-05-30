// hooks/useAuth.ts
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/lib/api/auth';
import { clearTokens, getRefreshToken } from '@/lib/api/client';
import { useRouter } from 'next/navigation';

export function useAuth() {
  const { user, isAuthenticated, setUser, clearAuth } = useAuthStore();
  const router = useRouter();

  const login = async (email: string, password: string) => {
    const result = await authApi.login({ email, password });
    setUser(result.user);
    return result;
  };

  const signup = async (email: string, password: string, fullName: string) => {
    const result = await authApi.signup({ email, password, full_name: fullName });
    setUser(result.user);
    return result;
  };

  const logout = async () => {
    const refreshToken = getRefreshToken();
    if (refreshToken) {
      await authApi.logout(refreshToken).catch(() => {});
    }
    clearAuth();
    clearTokens();
    router.push('/login');
  };

  return { user, isAuthenticated, login, signup, logout };
}
