'use client';
import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

export default function RootPage() {
  const router = useRouter();
  useEffect(() => {
    // Check if user has a token stored
    const token = typeof window !== 'undefined' ? localStorage.getItem('fingest_access') : null;
    router.replace(token ? '/overview' : '/login');
  }, [router]);
  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#0a0c14' }}>
      <p style={{ color: '#888' }}>Loading...</p>
    </div>
  );
}
