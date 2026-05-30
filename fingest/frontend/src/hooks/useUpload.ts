// hooks/useUpload.ts
// Custom hook that manages the full upload state machine

import { useState, useCallback } from 'react';
import type { UploadState, UploadResponse } from '@/types';
import { uploadStatement, ApiError } from '@/utils/api';

const INITIAL_STATE: UploadState = {
  status: 'idle',
  progress: 0,
  error: null,
  result: null,
};

export function useUpload() {
  const [state, setState] = useState<UploadState>(INITIAL_STATE);

  const upload = useCallback(async (file: File) => {
    setState({ status: 'uploading', progress: 0, error: null, result: null });

    try {
      const result = await uploadStatement(file, (pct) => {
        // 0-80% = upload, 80-99% = server processing
        if (pct < 100) {
          setState((s) => ({ ...s, progress: pct, status: 'uploading' }));
        } else {
          setState((s) => ({ ...s, progress: 95, status: 'processing' }));
        }
      });

      setState({ status: 'success', progress: 100, error: null, result });
    } catch (err) {
      const message = err instanceof ApiError ? err.message : 'An unexpected error occurred.';
      setState({ status: 'error', progress: 0, error: message, result: null });
    }
  }, []);

  const reset = useCallback(() => setState(INITIAL_STATE), []);

  return { ...state, upload, reset };
}
