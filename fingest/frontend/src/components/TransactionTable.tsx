'use client';

import React, { useState } from 'react';
import type { TransactionPreview } from '@/types';

interface TransactionTableProps {
  transactions: TransactionPreview[];
}

function EventBadge({ type, subtype }: { type: string; subtype: string }) {
  const cls = type === 'Income'
    ? 'badge-income'
    : type === 'Expense'
    ? 'badge-expense'
    : type === 'Investment Debit'
    ? 'badge-investment-debit'
    : 'badge-investment-credit';

  return (
    <div>
      <span
        className={cls}
        style={{
          fontSize: '0.65rem',
          padding: '2px 8px',
          borderRadius: '999px',
          fontWeight: 600,
          letterSpacing: '0.05em',
          display: 'inline-block',
        }}
      >
        {type}
      </span>
      {subtype && (
        <span
          style={{
            display: 'block',
            fontSize: '0.65rem',
            color: 'var(--text-muted)',
            marginTop: '2px',
          }}
        >
          {subtype}
        </span>
      )}
    </div>
  );
}

function ConfidenceDot({ confidence }: { confidence: number }) {
  const pct = Math.round(confidence * 100);
  const color =
    pct >= 80 ? 'var(--accent-green)' : pct >= 50 ? 'var(--accent-amber)' : 'var(--accent-red)';

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
      <div
        style={{
          width: '6px',
          height: '6px',
          borderRadius: '50%',
          background: color,
          flexShrink: 0,
        }}
      />
      <span style={{ fontSize: '0.72rem', color }}>{pct}%</span>
    </div>
  );
}

const TH_STYLE: React.CSSProperties = {
  padding: '0.6rem 1rem',
  textAlign: 'left',
  fontSize: '0.65rem',
  fontWeight: 600,
  color: 'var(--text-muted)',
  textTransform: 'uppercase',
  letterSpacing: '0.08em',
  borderBottom: '1px solid var(--border)',
  whiteSpace: 'nowrap',
  background: 'var(--bg-surface)',
};

const TD_STYLE: React.CSSProperties = {
  padding: '0.75rem 1rem',
  fontSize: '0.78rem',
  color: 'var(--text-secondary)',
  borderBottom: '1px solid var(--border-subtle)',
  verticalAlign: 'middle',
};

function formatAmount(val: number): string {
  if (val === 0) return '—';
  return new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(val);
}

const PAGE_SIZE = 20;

export function TransactionTable({ transactions }: TransactionTableProps) {
  const [page, setPage] = useState(0);
  const totalPages = Math.ceil(transactions.length / PAGE_SIZE);
  const slice = transactions.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

  return (
    <div>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '1rem',
        }}
      >
        <h3
          className="font-display"
          style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)' }}
        >
          Transaction Preview
          <span
            style={{
              marginLeft: '0.5rem',
              fontSize: '0.75rem',
              color: 'var(--text-muted)',
              fontWeight: 400,
            }}
          >
            ({transactions.length} rows)
          </span>
        </h3>

        {/* Pagination */}
        {totalPages > 1 && (
          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
              style={{
                padding: '0.3rem 0.75rem',
                fontSize: '0.72rem',
                background: 'var(--bg-card)',
                border: '1px solid var(--border)',
                borderRadius: '5px',
                color: page === 0 ? 'var(--text-muted)' : 'var(--text-secondary)',
                cursor: page === 0 ? 'not-allowed' : 'pointer',
              }}
            >
              ← Prev
            </button>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              {page + 1} / {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              disabled={page === totalPages - 1}
              style={{
                padding: '0.3rem 0.75rem',
                fontSize: '0.72rem',
                background: 'var(--bg-card)',
                border: '1px solid var(--border)',
                borderRadius: '5px',
                color: page === totalPages - 1 ? 'var(--text-muted)' : 'var(--text-secondary)',
                cursor: page === totalPages - 1 ? 'not-allowed' : 'pointer',
              }}
            >
              Next →
            </button>
          </div>
        )}
      </div>

      <div
        style={{
          background: 'var(--bg-card)',
          border: '1px solid var(--border)',
          borderRadius: '10px',
          overflow: 'hidden',
        }}
      >
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr>
                <th style={TH_STYLE}>#</th>
                <th style={TH_STYLE}>Account</th>
                <th style={TH_STYLE}>Date</th>
                <th style={TH_STYLE}>Description</th>
                <th style={{ ...TH_STYLE, textAlign: 'right' }}>Debit ₹</th>
                <th style={{ ...TH_STYLE, textAlign: 'right' }}>Credit ₹</th>
                <th style={{ ...TH_STYLE, textAlign: 'right' }}>Balance ₹</th>
                <th style={TH_STYLE}>Category</th>
                <th style={TH_STYLE}>AI</th>
              </tr>
            </thead>
            <tbody>
              {slice.map((txn, i) => (
                <tr
                  key={i}
                  style={{
                    transition: 'background 0.15s',
                  }}
                  onMouseEnter={(e) =>
                    ((e.currentTarget as HTMLTableRowElement).style.background = 'var(--bg-hover)')
                  }
                  onMouseLeave={(e) =>
                    ((e.currentTarget as HTMLTableRowElement).style.background = 'transparent')
                  }
                >
                  <td style={{ ...TD_STYLE, color: 'var(--text-muted)', width: '40px' }}>
                    {page * PAGE_SIZE + i + 1}
                  </td>
                  <td style={{ ...TD_STYLE, maxWidth: '120px' }}>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                      {txn.account_holder_name || '—'}
                    </span>
                  </td>
                  <td style={{ ...TD_STYLE, whiteSpace: 'nowrap', color: 'var(--text-secondary)' }}>
                    {txn.date}
                  </td>
                  <td
                    style={{
                      ...TD_STYLE,
                      maxWidth: '280px',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      color: 'var(--text-primary)',
                    }}
                    title={txn.description}
                  >
                    {txn.description}
                  </td>
                  <td style={{ ...TD_STYLE, textAlign: 'right', color: txn.debit > 0 ? 'var(--accent-red)' : 'var(--text-muted)' }}>
                    {formatAmount(txn.debit)}
                  </td>
                  <td style={{ ...TD_STYLE, textAlign: 'right', color: txn.credit > 0 ? 'var(--accent-green)' : 'var(--text-muted)' }}>
                    {formatAmount(txn.credit)}
                  </td>
                  <td style={{ ...TD_STYLE, textAlign: 'right' }}>
                    {formatAmount(txn.balance)}
                  </td>
                  <td style={TD_STYLE}>
                    <EventBadge type={txn.event_type} subtype={txn.event_subtype} />
                  </td>
                  <td style={TD_STYLE}>
                    <ConfidenceDot confidence={txn.ai_confidence} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
