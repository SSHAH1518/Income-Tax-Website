// lib/api/documents.ts
import { apiClient } from './client';

export const documentsApi = {
  /**
   * Upload a bank statement. Processes synchronously — waits for full result.
   * For 700+ transaction statements, expect 30-60 seconds.
   */
  async upload(file: File, onProgress?: (pct: number) => void) {
    const form = new FormData();
    form.append('file', file);
    const { data } = await apiClient.post('/documents/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 300000, // 5 minutes for large statements
      onUploadProgress: (e) => {
        // Bytes uploaded → 10% of total progress (processing takes the rest)
        if (e.total && onProgress) {
          onProgress(Math.round((e.loaded / e.total) * 10));
        }
      },
    });
    return data.data;
  },

  async list(page = 1, pageSize = 20) {
    const { data } = await apiClient.get('/documents', {
      params: { page, page_size: pageSize },
    });
    return data.data;
  },

  async getStatus(documentId: string) {
    const { data } = await apiClient.get(`/documents/${documentId}/status`);
    return data.data;
  },

  async delete(documentId: string) {
    await apiClient.delete(`/documents/${documentId}`);
  },
};
