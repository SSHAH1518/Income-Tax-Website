'use client';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

function fmt(n: number) {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n || 0);
}

function Row({ label, value, bold }: { label: string; value: string; bold?: boolean }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.6rem 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
      <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{label}</span>
      <span style={{ fontSize: '0.85rem', fontWeight: bold ? 700 : 500, color: bold ? 'var(--primary)' : 'var(--text)' }}>{value}</span>
    </div>
  );
}

function currentFY() {
  const now = new Date();
  const month = now.getMonth() + 1;
  const year = now.getFullYear();
  return month >= 4
    ? `${year}-${String(year + 1).slice(2)}`
    : `${year - 1}-${String(year).slice(2)}`;
}

export default function TaxPage() {
  const [fy, setFy] = useState(currentFY);
  const [regime, setRegime] = useState<'new' | 'old'>('new');

  const { data, isLoading } = useQuery({
    queryKey: ['tax', fy, regime],
    queryFn: async () => {
      const { data } = await apiClient.get('/tax/estimate', { params: { financial_year: fy, regime } });
      return data.data;
    },
  });

  const { data: cmp } = useQuery({
    queryKey: ['tax-cmp', fy],
    queryFn: async () => {
      const { data } = await apiClient.get('/tax/regime-comparison', { params: { financial_year: fy } });
      return data.data;
    },
  });

  const d = data || {};
  const gi = d.gross_income || {};

  return (
    <div style={{ padding: '2rem', maxWidth: '900px' }}>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.25rem' }}>Tax Estimation</h1>
        <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Computed from your uploaded transactions. Consult a CA before filing.</p>
      </div>

      {/* Controls */}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '2rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
        <div>
          <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginBottom: '4px' }}>Financial Year</p>
          <input value={fy} onChange={e => setFy(e.target.value)}
            style={{ padding: '0.5rem 0.85rem', fontSize: '0.85rem', borderRadius: '6px', width: '130px' }} />
        </div>
        <div>
          <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginBottom: '4px' }}>Tax Regime</p>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            {(['new', 'old'] as const).map(r => (
              <button key={r} onClick={() => setRegime(r)} style={{
                padding: '0.5rem 1.25rem',
                background: regime === r ? 'var(--primary)' : 'transparent',
                color: regime === r ? 'var(--primary-fg)' : 'var(--text-muted)',
                border: `1px solid ${regime === r ? 'var(--primary)' : 'var(--border)'}`,
                borderRadius: '6px', fontSize: '0.82rem', fontWeight: 500, cursor: 'pointer', textTransform: 'capitalize',
              }}>{r} Regime</button>
            ))}
          </div>
        </div>
      </div>

      {isLoading ? (
        <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>Computing...</div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
          {/* Income */}
          <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.5rem' }}>
            <p style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '1rem' }}>INCOME BREAKDOWN</p>
            {gi.salary > 0 && <Row label="Salary" value={fmt(gi.salary)} />}
            {gi.interest > 0 && <Row label="Interest" value={fmt(gi.interest)} />}
            {gi.dividend > 0 && <Row label="Dividend" value={fmt(gi.dividend)} />}
            {gi.other > 0 && <Row label="Other" value={fmt(gi.other)} />}
            <Row label="Total Gross Income" value={fmt(gi.salary + gi.interest + gi.dividend + gi.other || 0)} bold />
          </div>

          {/* Tax */}
          <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.5rem' }}>
            <p style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '1rem' }}>TAX COMPUTATION ({regime.toUpperCase()})</p>
            <Row label="Taxable Income" value={fmt(d.taxable_income)} />
            <Row label="Slab Tax" value={fmt(d.tax_breakdown?.slab_tax)} />
            <Row label="Surcharge" value={fmt(d.tax_breakdown?.surcharge)} />
            <Row label="Cess (4%)" value={fmt(d.tax_breakdown?.cess)} />
            <Row label="Total Tax" value={fmt(d.tax_breakdown?.total_tax)} bold />
            <Row label="TDS Deducted" value={fmt(d.tax_breakdown?.tds_already_deducted)} />
            <Row label="Net Payable" value={fmt(d.tax_breakdown?.net_payable)} bold />
          </div>

          {/* Regime comparison */}
          {cmp && (
            <div style={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1.5rem', gridColumn: '1 / -1' }}>
              <p style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '1rem' }}>REGIME COMPARISON</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
                {[
                  { label: 'Old Regime', value: fmt(cmp.old_regime?.total_tax) },
                  { label: 'New Regime', value: fmt(cmp.new_regime?.total_tax) },
                  { label: `Recommended: ${(cmp.recommended || '').toUpperCase()}`, value: `Save ${fmt(cmp.savings_by_switching)}`, accent: true },
                ].map(({ label, value, accent }) => (
                  <div key={label} style={{ textAlign: 'center', padding: '1rem', background: 'rgba(255,255,255,0.03)', borderRadius: '8px' }}>
                    <p style={{ fontSize: '0.7rem', color: accent ? 'var(--primary)' : 'var(--text-muted)', marginBottom: '0.4rem', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{label}</p>
                    <p style={{ fontSize: '1rem', fontWeight: 700, color: accent ? 'var(--primary)' : 'var(--text)' }}>{value}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
