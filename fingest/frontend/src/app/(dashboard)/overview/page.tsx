'use client';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

function fmt(n: number) {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n);
}

function StatCard({ label, value, sub, accent = 'var(--success)' }: {
  label: string; value: string; sub?: string; accent?: string;
}) {
  return (
    <div style={{
      background: 'var(--card)', border: '1px solid var(--border)',
      borderRadius: '10px', padding: '1.5rem', position: 'relative', overflow: 'hidden',
    }}>
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '2px', background: accent }} />
      <p style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '0.5rem' }}>{label}</p>
      <p style={{ fontSize: '1.6rem', fontWeight: 700, color: 'var(--text)' }}>{value}</p>
      {sub && <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>{sub}</p>}
    </div>
  );
}

function Skeleton() {
  return <div style={{ height: '110px', background: 'var(--card)', borderRadius: '10px', border: '1px solid var(--border)' }} />;
}

export default function OverviewPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['overview'],
    queryFn: async () => {
      const now = new Date();
      const month = now.getMonth() + 1; // 1-indexed: May = 5
      const year = now.getFullYear();
      // Indian FY: April (month 4) to March (month 3)
      const fy = month >= 4
        ? `${year}-${String(year + 1).slice(2)}`
        : `${year - 1}-${String(year).slice(2)}`;
      const { data } = await apiClient.get('/analytics/overview', { params: { financial_year: fy } });
      return data.data;
    },
  });

  const d = data || {};

  return (
    <div style={{ padding: '2rem', maxWidth: '1100px' }}>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.2rem' }}>Overview</h1>
        <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>FY {d.financial_year || '—'}</p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
        {isLoading ? (
          [...Array(6)].map((_, i) => <Skeleton key={i} />)
        ) : (
          <>
            <StatCard label="Total Income" value={fmt(d.total_income || 0)} accent="var(--success)" />
            <StatCard label="Total Expense" value={fmt(d.total_expense || 0)} accent="var(--danger)" />
            <StatCard label="Investments" value={fmt(d.total_investments || 0)} accent="var(--warning)" />
            <StatCard label="Net Savings" value={fmt(d.net_savings || 0)} accent="var(--info)" />
            <StatCard label="Savings Rate" value={`${d.savings_rate || 0}%`} sub={`${d.transaction_count || 0} transactions`} accent="#a78bfa" />
            <StatCard label="AI Review Pending" value={String(d.ai_review_pending || 0)} sub={`${d.documents_uploaded || 0} docs`} accent="var(--warning)" />
          </>
        )}
      </div>

      <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.5rem' }}>
        <p style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '1rem' }}>QUICK ACTIONS</p>
        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
          {[
            { href: '/upload', label: '↑ Upload Statement', primary: true },
            { href: '/transactions', label: '≡ Transactions', primary: false },
            { href: '/tax', label: '₹ Estimate Tax', primary: false },
            { href: '/ai-review', label: '⚡ Review Queue', primary: false },
          ].map(({ href, label, primary }) => (
            <a key={href} href={href} style={{
              padding: '0.5rem 1rem',
              background: primary ? 'var(--primary)' : 'transparent',
              color: primary ? 'var(--primary-fg)' : 'var(--text-muted)',
              border: `1px solid ${primary ? 'var(--primary)' : 'var(--border)'}`,
              borderRadius: '6px', fontSize: '0.82rem', fontWeight: primary ? 600 : 400,
            }}>{label}</a>
          ))}
        </div>
      </div>
    </div>
  );
}
