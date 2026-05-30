// lib/api/analytics.ts
import { apiClient } from './client';

export const analyticsApi = {
  async getOverview(financialYear?: string) {
    const { data } = await apiClient.get('/analytics/overview', {
      params: financialYear ? { financial_year: financialYear } : {},
    });
    return data.data;
  },

  async getCashflow(financialYear?: string) {
    const { data } = await apiClient.get('/analytics/cashflow', {
      params: financialYear ? { financial_year: financialYear } : {},
    });
    return data.data;
  },

  async getExpenseBreakdown(financialYear?: string, month?: string) {
    const { data } = await apiClient.get('/analytics/expense-breakdown', {
      params: { financial_year: financialYear, month },
    });
    return data.data;
  },
};

export const taxApi = {
  async estimate(financialYear?: string, regime: string = 'new') {
    const { data } = await apiClient.get('/tax/estimate', {
      params: { financial_year: financialYear, regime },
    });
    return data.data;
  },

  async compareRegimes(financialYear?: string) {
    const { data } = await apiClient.get('/tax/regime-comparison', {
      params: { financial_year: financialYear },
    });
    return data.data;
  },
};
