// lib/api/auth.ts
import { apiClient, setTokens, clearTokens } from './client';

export interface LoginPayload { email: string; password: string; }
export interface SignupPayload { email: string; password: string; full_name: string; role?: string; }
export interface AuthUser { id: string; email: string; full_name: string; role: string; }

export const authApi = {
  async login(payload: LoginPayload): Promise<{ user: AuthUser; access_token: string; refresh_token: string }> {
    const { data } = await apiClient.post('/auth/login', payload);
    const { user, tokens } = data.data;
    setTokens(tokens.access_token, tokens.refresh_token);
    return { user, ...tokens };
  },

  async signup(payload: SignupPayload): Promise<{ user: AuthUser; access_token: string; refresh_token: string }> {
    const { data } = await apiClient.post('/auth/signup', payload);
    const { user, tokens } = data.data;
    setTokens(tokens.access_token, tokens.refresh_token);
    return { user, ...tokens };
  },

  async logout(refreshToken: string): Promise<void> {
    try {
      await apiClient.post('/auth/logout', { refresh_token: refreshToken });
    } finally {
      clearTokens();
    }
  },

  async getMe(): Promise<AuthUser> {
    const { data } = await apiClient.get('/auth/me');
    return data.data;
  },
};
