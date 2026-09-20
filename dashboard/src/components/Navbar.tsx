import React, { useEffect, useState } from 'react';
import { ShieldCheck, UserCheck, Shield } from 'lucide-react';
import { NotificationCenter } from './NotificationCenter';
import { staffHeartbeat } from '../api/client';

export const Navbar: React.FC = () => {
  const [user, setUser] = useState<{ name?: string; email?: string; role?: string; username?: string }>({
    name: 'Authorized Staff',
    email: 'faculty@university.edu',
    role: 'STAFF',
  });

  useEffect(() => {
    const raw = localStorage.getItem('staff_user');
    if (raw) {
      try {
        const parsed = JSON.parse(raw);
        setUser(parsed);
      } catch {}
    }

    // Ping presence heartbeat on load and every 45 seconds
    staffHeartbeat();
    const interval = setInterval(() => {
      staffHeartbeat();
    }, 45000);
    return () => clearInterval(interval);
  }, []);

  return (
    <nav
      className="glass-card"
      style={{
        borderRadius: '0',
        borderLeft: 'none',
        borderRight: 'none',
        borderTop: 'none',
        padding: '14px 32px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        position: 'sticky',
        top: 0,
        zIndex: 100,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div
          style={{
            background: 'linear-gradient(135deg, #6366F1, #8B5CF6)',
            padding: '8px',
            borderRadius: '10px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <ShieldCheck size={24} color="#FFF" />
        </div>
        <div>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            Academic Integrity Portal
          </h2>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            Faculty Telemetry & Decision-Support System
          </p>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
        <NotificationCenter />

        <div style={{ width: '1px', height: '24px', background: 'var(--border-card)' }} />

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div
            style={{
              width: '36px',
              height: '36px',
              borderRadius: '50%',
              background: user.role === 'ADMIN' ? 'rgba(139, 92, 246, 0.25)' : 'rgba(99, 102, 241, 0.2)',
              border: `1px solid ${user.role === 'ADMIN' ? 'rgba(139, 92, 246, 0.5)' : 'rgba(99, 102, 241, 0.4)'}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: user.role === 'ADMIN' ? '#C084FC' : 'var(--accent-indigo)',
              fontWeight: 700,
            }}
          >
            {user.role === 'ADMIN' ? <Shield size={18} /> : <UserCheck size={18} />}
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <p style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                {user.name || user.username || 'Authorized Staff'}
              </p>
              {user.role === 'ADMIN' && (
                <span style={{ fontSize: '0.65rem', padding: '1px 5px', borderRadius: '4px', backgroundColor: 'rgba(139, 92, 246, 0.25)', color: '#C084FC', fontWeight: 700 }}>
                  ADMIN
                </span>
              )}
            </div>
            <p style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{user.email || 'faculty@university.edu'}</p>
          </div>
        </div>
      </div>
    </nav>
  );
};
