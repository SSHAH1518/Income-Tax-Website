'use client';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

const STATUS_COLORS: Record<string, string> = {
  completed: '#00e5a0',
  processing: '#ffb547',
  pending: '#4d7cfe',
  failed: '#ff4d6d',
};

export default function DocumentsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: async () => {
      const { data } = await apiClient.get('/documents', { params: { page: 1, page_size: 50 } });
      return data.data;
    },
  });

  const items: Record<string, unknown>[] = data?.items || [];

  return (
    <div style={{ padding: '2rem', maxWidth: '900px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.2rem' }}>Documents</h1>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{items.length} statements uploaded</p>
        </div>
        <a href="/upload" style={{
          padding: '0.55rem 1.25rem', background: 'var(--primary)',
          color: 'var(--primary-fg)', borderRadius: '6px',
          fontSize: '0.82rem', fontWeight: 600,
        }}>+ Upload New</a>
      </div>

      {isLoading && (
        <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>Loading...</div>
      )}

      {!isLoading && items.length === 0 && (
        <div style={{ textAlign: 'center', padding: '4rem 2rem', background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px' }}>
          <div style={{ fontSize: '2.5rem', marginBottom: '1rem' }}>📄</div>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>No documents uploaded yet.</p>
          <a href="/upload" style={{ color: 'var(--primary)', fontSize: '0.85rem' }}>Upload your first statement →</a>
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
        {items.map((doc) => {
          const status = String(doc.status || 'pending');
          const color = STATUS_COLORS[status] || 'var(--text-muted)';
          const date = doc.created_at
            ? new Date(String(doc.created_at)).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
            : '';

          return (
            <div key={String(doc.id)} style={{
              background: 'var(--card)', border: '1px solid var(--border)',
              borderRadius: '10px', padding: '1.25rem',
              display: 'flex', justifyContent: 'space-between',
              alignItems: 'center', gap: '1rem',
            }}>
              <div style={{ flex: 1, minWidth: 0 }}>
                <p style={{
                  fontSize: '0.88rem', fontWeight: 500, color: 'var(--text)',
                  marginBottom: '0.3rem', overflow: 'hidden',
                  textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                }}>
                  {String(doc.file_name || '')}
                </p>
                <div style={{ display: 'flex', gap: '1rem', fontSize: '0.72rem', color: 'var(--text-muted)', flexWrap: 'wrap' }}>
                  {doc.bank_name && <span>🏦 {String(doc.bank_name)}</span>}
                  {doc.account_holder_name && <span>👤 {String(doc.account_holder_name)}</span>}
                  {doc.transaction_count ? <span>📊 {Number(doc.transaction_count).toLocaleString()} transactions</span> : null}
                  {date && <span>📅 {date}</span>}
                </div>
              </div>
              <span style={{
                fontSize: '0.7rem', padding: '3px 10px', borderRadius: '999px',
                fontWeight: 600, color, background: `${color}22`,
                textTransform: 'capitalize', flexShrink: 0,
              }}>
                {status}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
