'use client';
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

const EVENT_TYPES = ['Income', 'Expense', 'Investment Debit', 'Investment Credit'];
const SUBTYPES: Record<string, string[]> = {
  'Income': ['Salary', 'Dividend', 'Interest'],
  'Expense': ['Any Expense'],
  'Investment Debit': ['ICICI Demat', 'Axis Demat', 'Mutual Funds', "Bonds/FD's"],
  'Investment Credit': ['ICICI Demat', 'Axis Demat', 'Mutual Funds', "Bonds/FD's"],
};

const SEL: React.CSSProperties = {
  padding: '0.45rem 0.75rem', fontSize: '0.8rem',
  background: 'rgba(255,255,255,0.05)',
  border: '1px solid var(--border)', borderRadius: '5px',
  color: 'var(--text)', cursor: 'pointer',
};

export default function AIReviewPage() {
  const qc = useQueryClient();
  const [corrections, setCorrections] = useState<Record<string, { event_type: string; event_subtype: string; event_subtype_subtype: string }>>({});

  const { data, isLoading } = useQuery({
    queryKey: ['ai-review'],
    queryFn: async () => {
      const { data } = await apiClient.get('/ai/review-queue', { params: { page: 1, page_size: 20 } });
      return data.data;
    },
  });

  const correct = useMutation({
    mutationFn: async ({ id, payload }: { id: string; payload: object }) => {
      await apiClient.post(`/ai/review-queue/${id}/correct`, payload);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['ai-review'] }),
  });

  const skip = useMutation({
    mutationFn: async (id: string) => {
      await apiClient.post(`/ai/review-queue/${id}/skip`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['ai-review'] }),
  });

  const items: Record<string, unknown>[] = data?.items || [];
  const total: number = data?.total || 0;

  return (
    <div style={{ padding: '2rem', maxWidth: '900px' }}>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>AI Review Queue</h1>
        <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
          {total} transactions need review — AI confidence was below 75%
        </p>
      </div>

      {isLoading && <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>Loading...</p>}

      {!isLoading && items.length === 0 && (
        <div style={{ textAlign: 'center', padding: '4rem', background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px' }}>
          <div style={{ fontSize: '2rem', marginBottom: '0.75rem' }}>✓</div>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>All clear — nothing pending review.</p>
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        {items.map((item) => {
          const id = String(item.id || item._id || '');
          const aiCls = item.ai_classification as Record<string, unknown> || {};
          const cor = corrections[id] || {
            event_type: String(aiCls.event_type || 'Expense'),
            event_subtype: String(aiCls.event_subtype || 'Any Expense'),
            event_subtype_subtype: 'NA',
          };
          const subtypes = SUBTYPES[cor.event_type] || ['Any Expense'];
          const pct = Math.round(Number(aiCls.confidence || 0) * 100);

          return (
            <div key={id} style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.25rem' }}>
              {/* Transaction info */}
              <div style={{ marginBottom: '1rem' }}>
                <p style={{ fontSize: '0.9rem', fontWeight: 500, color: 'var(--text)', marginBottom: '0.3rem' }}>
                  {String(item.description || '')}
                </p>
                <div style={{ display: 'flex', gap: '1rem', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  <span>₹{Number(item.amount || 0).toLocaleString('en-IN')}</span>
                  <span>AI: {String(aiCls.event_type || '')} / {String(aiCls.event_subtype || '')}</span>
                  <span style={{ color: '#ffb547' }}>{pct}% confidence</span>
                </div>
              </div>

              {/* Correction dropdowns */}
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
                <select value={cor.event_type}
                  onChange={e => {
                    const et = e.target.value;
                    const subs = SUBTYPES[et] || [];
                    setCorrections(c => ({ ...c, [id]: { event_type: et, event_subtype: subs[0] || '', event_subtype_subtype: 'NA' } }));
                  }}
                  style={SEL}>
                  {EVENT_TYPES.map(et => <option key={et} value={et}>{et}</option>)}
                </select>
                <select value={cor.event_subtype}
                  onChange={e => setCorrections(c => ({ ...c, [id]: { ...cor, event_subtype: e.target.value } }))}
                  style={SEL}>
                  {subtypes.map(s => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>

              {/* Action buttons */}
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button
                  onClick={() => correct.mutate({ id, payload: cor })}
                  disabled={correct.isPending}
                  style={{ padding: '0.45rem 1rem', background: 'var(--primary)', color: 'var(--primary-fg)', border: 'none', borderRadius: '5px', fontSize: '0.78rem', fontWeight: 600, cursor: 'pointer' }}>
                  ✓ Apply
                </button>
                <button
                  onClick={() => skip.mutate(id)}
                  style={{ padding: '0.45rem 1rem', background: 'transparent', border: '1px solid var(--border)', borderRadius: '5px', fontSize: '0.78rem', color: 'var(--text-muted)', cursor: 'pointer' }}>
                  Skip
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
