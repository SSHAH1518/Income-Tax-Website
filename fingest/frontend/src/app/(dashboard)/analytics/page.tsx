'use client';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts';

function fmt(n: number) {
  if (n >= 100000) return `₹${(n / 100000).toFixed(1)}L`;
  if (n >= 1000) return `₹${(n / 1000).toFixed(0)}K`;
  return `₹${n}`;
}

const PIE_COLORS = ['#4d7cfe', '#00e5a0', '#ffb547', '#ff4d6d', '#a78bfa', '#f97316'];

function currentFY() {
  const now = new Date();
  const month = now.getMonth() + 1; // 1-indexed
  const year = now.getFullYear();
  return month >= 4
    ? `${year}-${String(year + 1).slice(2)}`
    : `${year - 1}-${String(year).slice(2)}`;
}

export default function AnalyticsPage() {
  const fy = currentFY();

  const { data: cashflow, isLoading } = useQuery({
    queryKey: ['cashflow', fy],
    queryFn: async () => {
      const { data } = await apiClient.get('/analytics/cashflow', { params: { financial_year: fy } });
      return data.data;
    },
  });

  const { data: expenses } = useQuery({
    queryKey: ['expenses', fy],
    queryFn: async () => {
      const { data } = await apiClient.get('/analytics/expense-breakdown', { params: { financial_year: fy } });
      return data.data;
    },
  });

  const months = cashflow?.months || [];
  const breakdown = expenses?.breakdown || [];

  const tooltipStyle = {
    contentStyle: { background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '12px', color: 'var(--text)' },
    labelStyle: { color: 'var(--text)' },
  };

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px' }}>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.2rem' }}>Analytics</h1>
        <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>FY {fy}</p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1.5rem' }}>
        {/* Monthly cashflow bar chart */}
        <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.5rem' }}>
          <p style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '1.5rem' }}>MONTHLY CASHFLOW</p>
          {isLoading ? (
            <div style={{ height: '260px', background: 'rgba(255,255,255,0.03)', borderRadius: '6px' }} />
          ) : months.length === 0 ? (
            <div style={{ height: '260px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.85rem' }}>
              No data yet. <a href="/upload" style={{ color: 'var(--primary)', marginLeft: '6px' }}>Upload a statement →</a>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={months}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                <XAxis dataKey="month" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tickFormatter={fmt} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip formatter={(v: number) => fmt(v)} {...tooltipStyle} />
                <Bar dataKey="total_income" name="Income" fill="#00e5a0" radius={[3, 3, 0, 0]} />
                <Bar dataKey="total_expense" name="Expense" fill="#ff4d6d" radius={[3, 3, 0, 0]} />
                <Bar dataKey="total_investment_debit" name="Investment" fill="#ffb547" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
          {/* Expense pie */}
          <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.5rem' }}>
            <p style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '1.5rem' }}>EXPENSE BREAKDOWN</p>
            {breakdown.length === 0 ? (
              <div style={{ height: '200px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.82rem' }}>No expense data</div>
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={breakdown} dataKey="amount" nameKey="subcategory" cx="50%" cy="50%" outerRadius={70}>
                    {breakdown.map((_: unknown, i: number) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Pie>
                  <Tooltip formatter={(v: number) => fmt(v)} {...tooltipStyle} />
                  <Legend formatter={v => <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{v}</span>} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Year summary */}
          <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.5rem' }}>
            <p style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '1.5rem' }}>YEAR SUMMARY</p>
            {cashflow && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {[
                  { label: 'Total Income', value: fmt(cashflow.yearly_income || 0), color: '#00e5a0' },
                  { label: 'Total Expense', value: fmt(cashflow.yearly_expense || 0), color: '#ff4d6d' },
                  { label: 'Net Savings', value: fmt(cashflow.yearly_net || 0), color: '#4d7cfe' },
                ].map(({ label, value, color }) => (
                  <div key={label} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.75rem', background: 'rgba(255,255,255,0.03)', borderRadius: '6px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: color }} />
                      <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{label}</span>
                    </div>
                    <span style={{ fontSize: '0.95rem', fontWeight: 700, color }}>{value}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
