'use client';

import React from 'react';
import type { UploadStatus } from '@/types';

interface UploadProgressProps {
  status: UploadStatus;
  progress: number;
  error: string | null;
  fileName?: string;
}

const STATUS_LABELS: Record<UploadStatus, string> = {
  idle: '',
  uploading: 'Uploading file...',
  processing: 'AI is classifying transactions...',
  success: 'Processing complete',
  error: 'Upload failed',
};

const STATUS_COLORS: Record<UploadStatus, string> = {
  idle: 'var(--text-muted)',
  uploading: 'var(--accent-blue)',
  processing: 'var(--accent-amber)',
  success: 'var(--accent-green)',
  error: 'var(--accent-red)',
};

export function UploadProgress({ status, progress, error, fileName }: UploadProgressProps) {
  if (status === 'idle') return null;

  const color = STATUS_COLORS[status];
  const label = STATUS_LABELS[status];
  const isAnimating = status === 'processing';

  return (
    <div
      style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border)',
        borderRadius: '10px',
        padding: '1.25rem 1.5rem',
        marginTop: '1rem',
      }}
    >
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
        <div>
          <span
            className="font-display"
            style={{ fontSize: '0.85rem', fontWeight: 600, color }}
          >
            {label}
          </span>
          {fileName && (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginLeft: '0.5rem' }}>
              {fileName}
            </span>
          )}
        </div>
        <span style={{ fontSize: '0.75rem', color, fontWeight: 500 }}>
          {status !== 'error' ? `${progress}%` : ''}
        </span>
      </div>

      {/* Progress bar */}
      {status !== 'error' && (
        <div
          style={{
            height: '4px',
            background: 'var(--bg-surface)',
            borderRadius: '2px',
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              height: '100%',
              width: `${progress}%`,
              background: color,
              borderRadius: '2px',
              transition: 'width 0.3s ease',
              animation: isAnimating ? 'pulse 1.5s ease-in-out infinite' : 'none',
            }}
          />
        </div>
      )}

      {/* Steps */}
      <div style={{ display: 'flex', gap: '1rem', marginTop: '0.75rem' }}>
        {[
          { label: 'Upload', done: progress >= 80 },
          { label: 'Parse', done: progress >= 90 },
          { label: 'Classify', done: progress >= 95 },
          { label: 'Store', done: status === 'success' },
        ].map((step) => (
          <div key={step.label} style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <span
              style={{
                width: '6px',
                height: '6px',
                borderRadius: '50%',
                background: step.done ? 'var(--accent-green)' : 'var(--border)',
                transition: 'background 0.3s',
                display: 'inline-block',
              }}
            />
            <span
              style={{
                fontSize: '0.7rem',
                color: step.done ? 'var(--text-secondary)' : 'var(--text-muted)',
              }}
            >
              {step.label}
            </span>
          </div>
        ))}
      </div>

      {/* Error message */}
      {error && (
        <p
          style={{
            marginTop: '0.75rem',
            fontSize: '0.8rem',
            color: 'var(--accent-red)',
            padding: '0.5rem 0.75rem',
            background: 'var(--accent-red-dim)',
            borderRadius: '6px',
            border: '1px solid rgba(255,77,109,0.2)',
          }}
        >
          {error}
        </p>
      )}

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.6; }
        }
      `}</style>
    </div>
  );
}
