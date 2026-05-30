// utils/api.ts
// Typed API client for communicating with the FastAPI backend

import type { UploadResponse, PaginatedTransactions } from '@/types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {}
    throw new ApiError(res.status, detail);
  }
  return res.json();
}

/**
 * Upload a bank statement file with progress tracking via XHR.
 */
export function uploadStatement(
  file: File,
  onProgress: (pct: number) => void,
): Promise<UploadResponse> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append('file', file);

    xhr.upload.addEventListener('progress', (e) => {
      if (e.lengthComputable) {
        const pct = Math.round((e.loaded / e.total) * 80); // 0-80% = upload phase
        onProgress(pct);
      }
    });

    xhr.addEventListener('load', () => {
      onProgress(100);
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText));
        } catch {
          reject(new ApiError(xhr.status, 'Invalid JSON response'));
        }
      } else {
        try {
          const body = JSON.parse(xhr.responseText);
          reject(new ApiError(xhr.status, body.detail || `HTTP ${xhr.status}`));
        } catch {
          reject(new ApiError(xhr.status, `HTTP ${xhr.status}`));
        }
      }
    });

    xhr.addEventListener('error', () => reject(new ApiError(0, 'Network error')));
    xhr.addEventListener('abort', () => reject(new ApiError(0, 'Upload aborted')));

    xhr.open('POST', `${API_BASE}/upload`);
    xhr.send(formData);
  });
}

/**
 * Fetch paginated transactions.
 */
export async function fetchTransactions(
  page = 1,
  pageSize = 20,
): Promise<PaginatedTransactions> {
  const res = await fetch(`${API_BASE}/transactions?page=${page}&page_size=${pageSize}`);
  return handleResponse<PaginatedTransactions>(res);
}

/**
 * Fetch transactions for a specific account holder.
 */
export async function fetchTransactionsByAccount(
  accountHolderName: string,
  page = 1,
  pageSize = 20,
): Promise<PaginatedTransactions> {
  const encoded = encodeURIComponent(accountHolderName);
  const res = await fetch(
    `${API_BASE}/transactions/${encoded}?page=${page}&page_size=${pageSize}`,
  );
  return handleResponse<PaginatedTransactions>(res);
}

/**
 * Health check.
 */
export async function healthCheck(): Promise<{ status: string; database: string }> {
  const res = await fetch(`${API_BASE}/health`);
  return handleResponse(res);
}
