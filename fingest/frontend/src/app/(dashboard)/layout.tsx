'use client';
import { useEffect } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import Link from 'next/link';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useState } from 'react';

const NAV = [
  { href: '/overview',     icon: '⊞',  label: 'Overview' },
  { href: '/upload',       icon: '↑',  label: 'Upload' },
  { href: '/transactions', icon: '≡',  label: 'Transactions' },
  { href: '/analytics',    icon: '◎',  label: 'Analytics' },
  { href: '/tax',          icon: '₹',  label: 'Tax' },
  { href: '/documents',    icon: '📄', label: 'Documents' },
  { href: '/ai-review',    icon: '⚡', label: 'AI Review' },
];

function getUser() {
  if (typeof window === 'undefined') return null;
  try {
    const raw = localStorage.getItem('fingest-auth');
    if (!raw) return null;
    return JSON.parse(raw)?.state?.user || null;
  } catch { return null; }
}

function DashboardShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    const token = typeof window !== 'undefined' ? localStorage.getItem('fingest_access') : null;
    if (!token) router.replace('/login');
  }, [router]);

  const user = getUser();

  const handleLogout = () => {
    localStorage.removeItem('fingest_access');
    localStorage.removeItem('fingest_refresh');
    localStorage.removeItem('fingest-auth');
    router.push('/login');
  };

  return (
    <div style={{ display: 'flex', minHeight: '100vh' }}>
      {/* Sidebar */}
      <aside style={{
        width: '220px', flexShrink: 0,
        background: 'var(--card)',
        borderRight: '1px solid var(--border)',
        display: 'flex', flexDirection: 'column',
        position: 'sticky', top: 0, height: '100vh', overflowY: 'auto',
      }}>
        {/* Logo */}
        <div style={{ padding: '1.25rem', borderBottom: '1px solid var(--border)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '1.2rem' }}>⚡</span>
            <span style={{ fontWeight: 700, fontSize: '1.1rem', color: 'var(--text)' }}>fingest</span>
          </div>
          <span style={{
            fontSize: '0.62rem', color: 'var(--primary)',
            background: 'rgba(0,229,160,0.1)', padding: '1px 6px',
            borderRadius: '4px', marginTop: '4px', display: 'inline-block',
          }}>STAGE 2</span>
        </div>

        {/* Nav links */}
        <nav style={{ flex: 1, padding: '0.75rem', display: 'flex', flexDirection: 'column', gap: '2px' }}>
          {NAV.map(({ href, icon, label }) => {
            const active = pathname === href;
            return (
              <Link key={href} href={href} style={{
                display: 'flex', alignItems: 'center', gap: '0.65rem',
                padding: '0.55rem 0.75rem', borderRadius: '6px',
                textDecoration: 'none',
                background: active ? 'rgba(0,229,160,0.12)' : 'transparent',
                color: active ? 'var(--primary)' : 'var(--text-muted)',
                fontSize: '0.84rem', fontWeight: active ? 600 : 400,
                transition: 'all 0.15s',
              }}>
                <span style={{ fontSize: '0.85rem', width: '18px', textAlign: 'center' }}>{icon}</span>
                {label}
              </Link>
            );
          })}
        </nav>

        {/* User — mounted check prevents hydration mismatch */}
        <div style={{ padding: '1rem', borderTop: '1px solid var(--border)' }}>
          <div style={{ fontSize: '0.8rem', fontWeight: 500, marginBottom: '2px', color: 'var(--text)', minHeight: '1.2rem' }}>
            {user?.full_name || ''}
          </div>
          <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginBottom: '0.6rem', minHeight: '1rem' }}>
            {user?.role || ''}
          </div>
          <button onClick={handleLogout} style={{
            width: '100%', padding: '0.4rem',
            background: 'transparent', border: '1px solid var(--border)',
            borderRadius: '5px', color: 'var(--text-muted)',
            fontSize: '0.75rem', cursor: 'pointer',
          }}>Sign out</button>
        </div>
      </aside>

      {/* Main content */}
      <main style={{ flex: 1, overflowY: 'auto' }}>
        {children}
      </main>
    </div>
  );
}

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  // QueryClient must be created here so ALL dashboard pages have access
  const [queryClient] = useState(() => new QueryClient({
    defaultOptions: { queries: { staleTime: 30_000, retry: 1 } },
  }));

  return (
    <QueryClientProvider client={queryClient}>
      <DashboardShell>{children}</DashboardShell>
    </QueryClientProvider>
  );
}
