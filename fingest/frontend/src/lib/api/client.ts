// lib/api/client.ts — Axios instance with JWT injection
import axios from 'axios';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 300000, // 5 min for large uploads
});

// Inject access token on every request
apiClient.interceptors.request.use(config => {
  const token = typeof window !== 'undefined' ? localStorage.getItem('fingest_access') : null;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// On 401 — redirect to login
apiClient.interceptors.response.use(
  res => res,
  err => {
    if (err.response?.status === 401 && typeof window !== 'undefined') {
      localStorage.removeItem('fingest_access');
      localStorage.removeItem('fingest_refresh');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);
