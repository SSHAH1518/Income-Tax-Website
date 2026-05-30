'use client';

import React, { useCallback, useState } from 'react';
import type { UploadStatus } from '@/types';

interface UploadZoneProps {
  onFileSelect: (file: File) => void;
  status: UploadStatus;
  disabled?: boolean;
}

const ACCEPTED = '.pdf,.xls,.xlsx';
const MAX_MB = 20;

export function UploadZone({ onFileSelect, status, disabled }: UploadZoneProps) {
  const [dragOver, setDragOver] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);

  const validate = (file: File): string | null => {
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!['pdf', 'xls', 'xlsx'].includes(ext || '')) {
      return `Unsupported format: .${ext}. Please upload PDF, XLS, or XLSX.`;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      return `File too large. Maximum size is ${MAX_MB}MB.`;
    }
    return null;
  };

  const handleFile = useCallback(
    (file: File) => {
      setFileError(null);
      const err = validate(file);
      if (err) {
        setFileError(err);
        return;
      }
      onFileSelect(file);
    },
    [onFileSelect],
  );

  const onDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
    e.target.value = '';
  };

  const isIdle = status === 'idle' || status === 'error';
  const isActive = dragOver && isIdle && !disabled;

  return (
    <div className="w-full">
      <div
        onDragOver={(e) => { e.preventDefault(); if (isIdle && !disabled) setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={isIdle && !disabled ? onDrop : undefined}
        style={{
          border: `1.5px dashed ${isActive ? 'var(--accent-green)' : 'var(--border)'}`,
          borderRadius: '12px',
          background: isActive ? 'var(--accent-green-dim)' : 'var(--bg-card)',
          padding: '3rem 2rem',
          textAlign: 'center',
          cursor: disabled ? 'not-allowed' : 'pointer',
          transition: 'all 0.2s ease',
          opacity: disabled ? 0.5 : 1,
          boxShadow: isActive ? '0 0 30px rgba(0,229,160,0.1)' : 'none',
        }}
        onClick={() => {
          if (!disabled && isIdle) {
            document.getElementById('file-input')?.click();
          }
        }}
      >
        <input
          id="file-input"
          type="file"
          accept={ACCEPTED}
          onChange={onInputChange}
          style={{ display: 'none' }}
          disabled={disabled}
        />

        {/* Icon */}
        <div style={{ marginBottom: '1rem' }}>
          <svg
            width="48"
            height="48"
            viewBox="0 0 24 24"
            fill="none"
            stroke={isActive ? 'var(--accent-green)' : 'var(--text-muted)'}
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            style={{ margin: '0 auto', display: 'block', transition: 'stroke 0.2s' }}
          >
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
        </div>

        <p
          className="font-display"
          style={{
            fontSize: '1.1rem',
            fontWeight: 600,
            color: isActive ? 'var(--accent-green)' : 'var(--text-primary)',
            margin: '0 0 0.5rem',
            transition: 'color 0.2s',
          }}
        >
          {isActive ? 'Drop to upload' : 'Drop your statement here'}
        </p>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: '0 0 1.5rem' }}>
          PDF · XLS · XLSX &nbsp;·&nbsp; max {MAX_MB}MB
        </p>

        <div
          style={{
            display: 'inline-block',
            padding: '0.5rem 1.5rem',
            border: '1px solid var(--border)',
            borderRadius: '6px',
            fontSize: '0.78rem',
            color: 'var(--text-secondary)',
            background: 'var(--bg-surface)',
            letterSpacing: '0.05em',
          }}
        >
          BROWSE FILE
        </div>
      </div>

      {fileError && (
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
          ⚠ {fileError}
        </p>
      )}
    </div>
  );
}
