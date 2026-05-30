'use client';

import React from 'react';
import type { AccountMetadata } from '@/types';

interface AccountCardProps {
  metadata: AccountMetadata;
  totalTransactions: number;
  storedRaw: number;
  storedNormalized: number;
}

function StatItem({ label, value }: { label: string; value: string | number }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
      <span style={{ fontSize: '0.68rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
        {label}
      </span>
      <span
        className="font-display"
        style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)' }}
      >
        {value}
      </span>
    </div>
  );
}

export function AccountCard({ metadata, totalTransactions, storedRaw, storedNormalized }: AccountCardProps) {
  return (
    <div
      style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border)',
        borderRadius: '12px',
        padding: '1.5rem',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      {/* Accent strip */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: '2px',
          background: 'linear-gradient(90deg, var(--accent-green), var(--accent-blue))',
        }}
      />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        {/* Account info */}
        <div>
          <p style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginBottom: '0.25rem', letterSpacing: '0.06em' }}>
            ACCOUNT HOLDER
          </p>
          <h2
            className="font-display"
            style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--text-primary)', margin: '0 0 0.5rem' }}
          >
            {metadata.account_holder_name || '—'}
          </h2>
          <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
            <span
              style={{
                fontSize: '0.75rem',
                color: 'var(--text-secondary)',
                background: 'var(--bg-surface)',
                padding: '0.2rem 0.6rem',
                borderRadius: '4px',
                border: '1px solid var(--border)',
              }}
            >
              A/C: {metadata.account_no || '—'}
            </span>
            <span
              style={{
                fontSize: '0.75rem',
                color: 'var(--accent-blue)',
                background: 'var(--accent-blue-dim)',
                padding: '0.2rem 0.6rem',
                borderRadius: '4px',
              }}
            >
              {metadata.bank_name || 'Unknown Bank'}
            </span>
          </div>
        </div>

        {/* Stats */}
        <div style={{ display: 'flex', gap: '2rem', flexWrap: 'wrap' }}>
          <StatItem label="Transactions" value={totalTransactions} />
          <StatItem label="Raw Stored" value={storedRaw} />
          <StatItem label="Classified" value={storedNormalized} />
        </div>
      </div>
    </div>
  );
}
