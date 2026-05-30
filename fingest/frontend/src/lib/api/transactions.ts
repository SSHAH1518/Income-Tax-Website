// lib/api/transactions.ts
import { apiClient } from './client';

export const transactionsApi = {
  async list(params: Record<string, unknown> = {}) {
    const { data } = await apiClient.get('/transactions', { params });
    return data.data;
  },

  async getById(id: string) {
    const { data } = await apiClient.get(`/transactions/${id}`);
    return data.data;
  },

  async update(id: string, payload: Record<string, unknown>) {
    const { data } = await apiClient.patch(`/transactions/${id}`, payload);
    return data;
  },

  async exportCsv(financialYear?: string) {
    const params = financialYear ? { financial_year: financialYear } : {};
    const response = await apiClient.get('/transactions/export/csv', {
      params,
      responseType: 'blob',
    });
    const url = URL.createObjectURL(response.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `transactions_${financialYear || 'all'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  },
};
