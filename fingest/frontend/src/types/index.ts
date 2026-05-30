// types/index.ts
// Shared TypeScript types mirroring backend Pydantic schemas

export interface AccountMetadata {
  account_holder_name: string;
  account_no: string;
  bank_name: string;
}

export interface TransactionPreview {
  account_holder_name: string;
  date: string;
  description: string;
  debit: number;
  credit: number;
  balance: number;
  event_type: string;
  event_subtype: string;
  ai_confidence: number;
}

export interface UploadResponse {
  success: boolean;
  message: string;
  account_metadata: AccountMetadata;
  total_transactions: number;
  stored_raw: number;
  stored_normalized: number;
  preview: TransactionPreview[];
}

export interface NormalizedTransaction {
  _id: string;
  account_holder_name: string;
  account_no: string;
  transaction_date: string;
  description: string;
  event_type: string;
  event_subtype: string;
  event_subtype_subtype: string;
  event_value: number;
  balance: number;
  source_file: string;
  bank_name: string;
  ai_confidence: number;
  created_at: string;
}

export interface PaginatedTransactions {
  total: number;
  page: number;
  page_size: number;
  transactions: NormalizedTransaction[];
}

export type UploadStatus = 'idle' | 'uploading' | 'processing' | 'success' | 'error';

export interface UploadState {
  status: UploadStatus;
  progress: number;
  error: string | null;
  result: UploadResponse | null;
}
