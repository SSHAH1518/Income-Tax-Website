'use client';
import { useState } from 'react';
import { apiClient } from '@/lib/api/client';

type Status = 'idle' | 'uploading' | 'done' | 'error';

interface Result {
  document_id: string;
  transaction_count: number;
  bank_name: string;
  account_holder_name: string;
  account_no: string;
}

export default function UploadPage() {
  const [status, setStatus] = useState<Status>('idle');
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [result, setResult] = useState<Result | null>(null);
  const [fileName, setFileName] = useState('');
  const [dragOver, setDragOver] = useState(false);

  const handleFile = async (file: File) => {
    const ext = '.' + (file.name.split('.').pop() || '').toLowerCase();
    if (!['.pdf', '.xls', '.xlsx'].includes(ext)) {
      setError(`Unsupported format: ${ext}. Use PDF, XLS, or XLSX.`);
      setStatus('error');
      return;
    }
    setError(''); setResult(null);
    setFileName(file.name);
    setStatus('uploading');
    setProgress(5);

    // Slowly advance progress bar while backend processes
    const timer = setInterval(() => setProgress(p => Math.min(p + 2, 88)), 1000);

    try {
      const form = new FormData();
      form.append('file', file);
      const { data } = await apiClient.post('/documents/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 300000,
      });
      clearInterval(timer);
      setProgress(100);
      setResult(data.data);
      setStatus('done');
    } catch (err: unknown) {
      clearInterval(timer);
      const msg = (err as { response?: { data?: { detail?: string; error?: string } } })?.response?.data?.detail
        || (err as { response?: { data?: { detail?: string; error?: string } } })?.response?.data?.error
        || 'Upload failed. Please try again.';
      setError(msg);
      setStatus('error');
      setProgress(0);
    }
  };

  const reset = () => { setStatus('idle'); setProgress(0); setError(''); setResult(null); setFileName(''); };

  const statusColor = status === 'done' ? '#00e5a0' : status === 'error' ? '#ff4d6d' : status === 'uploading' ? '#4d7cfe' : 'var(--text-muted)';
  const statusLabel = status === 'uploading' ? `Processing statement... (${progress}%)` : status === 'done' ? '✓ Complete' : status === 'error' ? '⚠ Failed' : '';

  return (
    <div style={{ padding: '2rem', maxWidth: '640px' }}>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>Upload Statement</h1>
        <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
          PDF · XLS · XLSX · max 20MB
        </p>
      </div>

      {/* Drop zone */}
      <div
        onDragOver={e => { e.preventDefault(); if (status === 'idle') setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={e => { e.preventDefault(); setDragOver(false); const f = e.dataTransfer.files[0]; if (f && status === 'idle') handleFile(f); }}
        onClick={() => { if (status === 'idle') document.getElementById('fu')?.click(); }}
        style={{
          border: `1.5px dashed ${dragOver ? '#00e5a0' : 'var(--border)'}`,
          borderRadius: '12px', padding: '3rem 2rem', textAlign: 'center',
          cursor: status === 'idle' ? 'pointer' : 'default',
          background: dragOver ? 'rgba(0,229,160,0.05)' : 'var(--card)',
          transition: 'all 0.2s',
          opacity: status === 'uploading' ? 0.6 : 1,
        }}>
        <input id="fu" type="file" accept=".pdf,.xls,.xlsx" style={{ display: 'none' }}
          onChange={e => { const f = e.target.files?.[0]; if (f) handleFile(f); e.target.value = ''; }} />
        <div style={{ fontSize: '2.5rem', marginBottom: '0.75rem' }}>📄</div>
        <p style={{ fontWeight: 600, fontSize: '1rem', marginBottom: '0.4rem', color: dragOver ? '#00e5a0' : 'var(--text)' }}>
          {dragOver ? 'Drop to upload' : 'Drop your bank statement here'}
        </p>
        <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: '1.5rem' }}>PDF, XLS, XLSX · max 20MB</p>
        <span style={{ padding: '0.45rem 1.25rem', border: '1px solid var(--border)', borderRadius: '5px', fontSize: '0.78rem', color: 'var(--text-muted)', background: 'rgba(255,255,255,0.04)' }}>
          BROWSE FILE
        </span>
      </div>

      {/* Status block */}
      {status !== 'idle' && (
        <div style={{ marginTop: '1rem', background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.25rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: statusColor }}>
              {statusLabel}
              {fileName && <span style={{ fontWeight: 400, color: 'var(--text-muted)', marginLeft: '0.5rem', fontSize: '0.72rem' }}>{fileName}</span>}
            </span>
          </div>

          {status !== 'error' && (
            <div style={{ height: '4px', background: 'rgba(255,255,255,0.08)', borderRadius: '2px', overflow: 'hidden', marginBottom: '0.75rem' }}>
              <div style={{ height: '100%', width: `${progress}%`, background: statusColor, borderRadius: '2px', transition: 'width 0.5s ease' }} />
            </div>
          )}

          {/* Step dots */}
          {status === 'uploading' && (
            <div style={{ display: 'flex', gap: '1.5rem', marginBottom: '0.75rem' }}>
              {[['Upload', 5], ['Parse', 25], ['Classify', 55], ['Store', 88]].map(([label, threshold]) => (
                <div key={label} style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: progress >= Number(threshold) ? '#00e5a0' : 'var(--border)', transition: 'background 0.3s' }} />
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{label}</span>
                </div>
              ))}
            </div>
          )}

          {error && (
            <p style={{ fontSize: '0.8rem', color: '#ff4d6d', padding: '0.5rem 0.75rem', background: 'rgba(255,77,109,0.1)', borderRadius: '6px', marginBottom: '0.75rem' }}>{error}</p>
          )}

          {/* Success result */}
          {status === 'done' && result && (
            <div>
              <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', padding: '0.75rem', background: 'rgba(255,255,255,0.03)', borderRadius: '8px', marginBottom: '1rem' }}>
                {[
                  ['Account Holder', result.account_holder_name || '—'],
                  ['Account No', result.account_no || '—'],
                  ['Bank', result.bank_name || '—'],
                  ['Transactions', String(result.transaction_count)],
                ].map(([label, value]) => (
                  <div key={label}>
                    <p style={{ fontSize: '0.62rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '2px' }}>{label}</p>
                    <p style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text)' }}>{value}</p>
                  </div>
                ))}
              </div>
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                <a href="/transactions" style={{ padding: '0.5rem 1.25rem', background: 'var(--primary)', color: 'var(--primary-fg)', borderRadius: '6px', fontSize: '0.82rem', fontWeight: 600 }}>
                  View Transactions →
                </a>
                <a href="/analytics" style={{ padding: '0.5rem 1rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                  Analytics
                </a>
                <button onClick={reset} style={{ padding: '0.5rem 1rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '0.82rem', color: 'var(--text-muted)', cursor: 'pointer' }}>
                  Upload Another
                </button>
              </div>
            </div>
          )}

          {status === 'error' && (
            <button onClick={reset} style={{ padding: '0.45rem 1rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '5px', fontSize: '0.78rem', color: 'var(--text-muted)', cursor: 'pointer' }}>
              Try Again
            </button>
          )}
        </div>
      )}

      {/* Info */}
      {status === 'idle' && (
        <div style={{ marginTop: '1.5rem', padding: '1rem', background: 'var(--card)', borderRadius: '8px', border: '1px solid var(--border)' }}>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', lineHeight: 1.6 }}>
            ℹ️ Processing runs in one step — extract, classify with AI, and store.
            Large statements (700+ transactions) take <strong style={{ color: 'var(--text)' }}>30–60 seconds</strong>. The page updates automatically when done.
          </p>
        </div>
      )}
    </div>
  );
}
