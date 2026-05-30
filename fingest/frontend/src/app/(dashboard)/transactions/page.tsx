'use client';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

const ET_COLORS: Record<string, string> = {
  'Income': 'var(--success)',
  'Expense': 'var(--danger)',
  'Investment Debit': 'var(--warning)',
  'Investment Credit': 'var(--info)',
};

function fmt(n: number) {
  if (n === null || n === undefined || n === 0) return '—';
  return new Intl.NumberFormat('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n);
}

function Badge({ type }: { type: string }) {
  const c = ET_COLORS[type] || 'var(--text-muted)';
  return (
    <span style={{ fontSize: '0.65rem', padding: '2px 8px', borderRadius: '999px', fontWeight: 600, color: c, background: `${c}22`, whiteSpace: 'nowrap' }}>
      {type}
    </span>
  );
}

function Dot({ score }: { score: number }) {
  const pct = Math.round((score || 0) * 100);
  const c = pct >= 80 ? 'var(--success)' : pct >= 50 ? 'var(--warning)' : 'var(--danger)';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
      <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: c, flexShrink: 0 }} />
      <span style={{ fontSize: '0.7rem', color: c }}>{pct}%</span>
    </div>
  );
}

export default function TransactionsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [fy, setFy] = useState('');
  const [eventType, setEventType] = useState('');
  const pageSize = 25;

  const { data, isLoading } = useQuery({
    queryKey: ['transactions', page, search, fy, eventType],
    queryFn: async () => {
      const params: Record<string, unknown> = { page, page_size: pageSize };
      if (search) params.search = search;
      if (fy) params.financial_year = fy;
      if (eventType) params.event_type = eventType;
      const { data } = await apiClient.get('/transactions', { params });
      return data.data;
    },
  });

  const items: Record<string, unknown>[] = data?.items || [];
  const total: number = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const TH: React.CSSProperties = {
    padding: '0.6rem 0.85rem', textAlign: 'left', fontSize: '0.65rem',
    fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase',
    letterSpacing: '0.07em', borderBottom: '1px solid var(--border)',
    background: 'rgba(255,255,255,0.02)', whiteSpace: 'nowrap',
  };
  const TD: React.CSSProperties = {
    padding: '0.65rem 0.85rem', fontSize: '0.78rem',
    color: 'var(--text-muted)', borderBottom: '1px solid var(--border)',
    verticalAlign: 'middle',
  };

  return (
    <div style={{ padding: '2rem', maxWidth: '1400px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.2rem' }}>Transactions</h1>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{total.toLocaleString()} total</p>
        </div>
        <button onClick={async () => {
          const params: Record<string, unknown> = { page: 1, page_size: 10000 };
          if (fy) params.financial_year = fy;
          const { data } = await apiClient.get('/transactions/export/csv', { params, responseType: 'blob' });
          const url = URL.createObjectURL(data);
          const a = document.createElement('a'); a.href = url; a.download = `transactions.csv`; a.click();
        }} style={{ padding: '0.5rem 1rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '6px', color: 'var(--text-muted)', fontSize: '0.78rem', cursor: 'pointer' }}>
          ↓ Export CSV
        </button>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1.5rem', flexWrap: 'wrap' }}>
        {[
          { val: search, set: setSearch, placeholder: 'Search description...' },
          { val: fy, set: setFy, placeholder: 'FY e.g. 2024-25' },
          { val: eventType, set: setEventType, placeholder: 'Category e.g. Income' },
        ].map(({ val, set, placeholder }, i) => (
          <input key={i} value={val} onChange={e => { set(e.target.value); setPage(1); }}
            placeholder={placeholder}
            style={{ padding: '0.5rem 0.85rem', fontSize: '0.78rem', minWidth: '180px', borderRadius: '6px' }} />
        ))}
        {(search || fy || eventType) && (
          <button onClick={() => { setSearch(''); setFy(''); setEventType(''); setPage(1); }}
            style={{ padding: '0.5rem 0.85rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '0.78rem', color: 'var(--text-muted)', cursor: 'pointer' }}>
            Clear
          </button>
        )}
      </div>

      <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', overflow: 'hidden' }}>
        <div style={{ overflowX: 'auto' }}>
          {isLoading ? (
            <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.85rem' }}>Loading...</div>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  {['Date', 'Description', 'Debit ₹', 'Credit ₹', 'Balance ₹', 'Category', 'AI'].map(h => (
                    <th key={h} style={TH}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {items.length === 0 ? (
                  <tr><td colSpan={7} style={{ ...TD, textAlign: 'center', padding: '3rem' }}>
                    No transactions found. <a href="/upload" style={{ color: 'var(--primary)' }}>Upload a statement</a>
                  </td></tr>
                ) : items.map((t, i) => (
                  <tr key={i}
                    onMouseEnter={e => (e.currentTarget.style.background = 'rgba(255,255,255,0.02)')}
                    onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}>
                    <td style={{ ...TD, whiteSpace: 'nowrap', fontFamily: 'var(--font-mono, monospace)' }}>
                      {String(t.transaction_date || '').slice(0, 10)}
                    </td>
                    <td style={{ ...TD, maxWidth: '260px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: 'var(--text)' }}
                      title={String(t.description || '')}>
                      {String(t.description || '')}
                    </td>
                    <td style={{ ...TD, textAlign: 'right', color: Number(t.debit) > 0 ? 'var(--danger)' : 'var(--text-muted)' }}>
                      {fmt(Number(t.debit))}
                    </td>
                    <td style={{ ...TD, textAlign: 'right', color: Number(t.credit) > 0 ? 'var(--success)' : 'var(--text-muted)' }}>
                      {fmt(Number(t.credit))}
                    </td>
                    <td style={{ ...TD, textAlign: 'right' }}>{fmt(Number(t.balance))}</td>
                    <td style={TD}><Badge type={String(t.event_type || '')} /></td>
                    <td style={TD}><Dot score={Number(t.ai_confidence)} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {totalPages > 1 && (
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.75rem 1rem', borderTop: '1px solid var(--border)' }}>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Page {page} of {totalPages}</span>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
                style={{ padding: '0.3rem 0.75rem', fontSize: '0.72rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '5px', cursor: page === 1 ? 'not-allowed' : 'pointer', color: 'var(--text-muted)' }}>← Prev</button>
              <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}
                style={{ padding: '0.3rem 0.75rem', fontSize: '0.72rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '5px', cursor: page === totalPages ? 'not-allowed' : 'pointer', color: 'var(--text-muted)' }}>Next →</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
