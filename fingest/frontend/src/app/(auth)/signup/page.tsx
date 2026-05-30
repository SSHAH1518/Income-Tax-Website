'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import axios from 'axios';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export default function SignupPage() {
  const router = useRouter();
  const [form, setForm] = useState({ email: '', password: '', full_name: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(''); setLoading(true);
    try {
      const { data } = await axios.post(`${API}/auth/signup`, form);
      const { tokens, user } = data.data;
      localStorage.setItem('fingest_access', tokens.access_token);
      localStorage.setItem('fingest_refresh', tokens.refresh_token);
      localStorage.setItem('fingest-auth', JSON.stringify({ state: { user, isAuthenticated: true } }));
      router.replace('/overview');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      setError(msg || 'Registration failed. Please try again.');
    } finally { setLoading(false); }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--background)', padding: '1rem' }}>
      <div style={{ width: '100%', maxWidth: '380px', background: 'var(--card)', border: '1px solid var(--border)', borderRadius: '12px', padding: '2.5rem' }}>
        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <div style={{ fontSize: '1.8rem', marginBottom: '0.5rem' }}>⚡</div>
          <h1 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '0.25rem' }}>fingest</h1>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Create your account</p>
        </div>

        {error && (
          <div style={{ padding: '0.75rem', background: 'rgba(255,77,109,0.1)', border: '1px solid rgba(255,77,109,0.3)', borderRadius: '6px', color: 'var(--danger)', fontSize: '0.82rem', marginBottom: '1rem' }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {[
            { label: 'Full Name', key: 'full_name', type: 'text', placeholder: 'Somin Shah' },
            { label: 'Email', key: 'email', type: 'email', placeholder: 'you@example.com' },
            { label: 'Password', key: 'password', type: 'password', placeholder: '8+ characters' },
          ].map(({ label, key, type, placeholder }) => (
            <div key={key}>
              <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: '4px' }}>{label}</label>
              <input type={type} value={form[key as keyof typeof form]}
                onChange={e => setForm({ ...form, [key]: e.target.value })}
                required placeholder={placeholder} minLength={key === 'password' ? 8 : undefined}
                style={{ width: '100%', padding: '0.6rem 0.85rem', fontSize: '0.9rem' }} />
            </div>
          ))}
          <button type="submit" disabled={loading} style={{
            marginTop: '0.5rem', padding: '0.7rem',
            background: loading ? 'var(--border)' : 'var(--primary)',
            color: loading ? 'var(--text-muted)' : 'var(--primary-fg)',
            border: 'none', borderRadius: '6px', fontSize: '0.9rem',
            fontWeight: 600, cursor: loading ? 'not-allowed' : 'pointer',
          }}>{loading ? 'Creating account...' : 'Create Account'}</button>
        </form>

        <p style={{ marginTop: '1.5rem', textAlign: 'center', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
          Have an account?{' '}
          <Link href="/login" style={{ color: 'var(--primary)' }}>Sign in</Link>
        </p>
      </div>
    </div>
  );
}
