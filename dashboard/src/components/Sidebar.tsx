import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Calendar,
  PlusCircle,
  FileSpreadsheet,
  LogOut,
  Shield,
} from 'lucide-react';
import { staffLogout } from '../api/client';

export const Sidebar: React.FC = () => {
  const navigate = useNavigate();

  const storedUser = localStorage.getItem('staff_user');
  let isAdmin = true; // Show admin or check parsed
  if (storedUser) {
    try {
      const parsed = JSON.parse(storedUser);
      isAdmin = parsed.role === 'ADMIN';
    } catch {}
  }

  const navItems = [
    { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Exam Sessions', path: '/sessions', icon: Calendar },
    { label: 'Create Session', path: '/sessions/create', icon: PlusCircle },
    { label: 'Audit Reports', path: '/reports', icon: FileSpreadsheet },
    ...(isAdmin ? [{ label: 'Admin Dashboard', path: '/admin', icon: Shield }] : []),
  ];

  const handleSignOut = async () => {
    await staffLogout();
    navigate('/login');
  };

  return (
    <aside
      className="glass-card"
      style={{
        width: '240px',
        minHeight: 'calc(100vh - 65px)',
        borderRadius: 0,
        borderTop: 'none',
        borderBottom: 'none',
        borderLeft: 'none',
        padding: '24px 16px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
      }}
    >
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <p
          style={{
            fontSize: '0.7rem',
            fontWeight: 700,
            color: 'var(--text-muted)',
            letterSpacing: '0.08em',
            textTransform: 'uppercase',
            marginBottom: '8px',
            paddingLeft: '12px',
          }}
        >
          Faculty Portal
        </p>

        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                padding: '10px 14px',
                borderRadius: '8px',
                fontSize: '0.9rem',
                fontWeight: 500,
                color: isActive ? '#FFF' : 'var(--text-secondary)',
                background: isActive ? 'linear-gradient(135deg, rgba(99, 102, 241, 0.25), rgba(139, 92, 246, 0.25))' : 'transparent',
                border: isActive ? '1px solid rgba(99, 102, 241, 0.3)' : '1px solid transparent',
                textDecoration: 'none',
                transition: 'all 0.2s ease',
              })}
            >
              <Icon size={18} />
              {item.label}
            </NavLink>
          );
        })}
      </div>

      <div>
        <button
          onClick={handleSignOut}
          style={{
            width: '100%',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            padding: '10px 14px',
            borderRadius: '8px',
            fontSize: '0.9rem',
            fontWeight: 500,
            color: '#F87171',
            background: 'rgba(239, 68, 68, 0.08)',
            border: '1px solid rgba(239, 68, 68, 0.2)',
            cursor: 'pointer',
          }}
        >
          <LogOut size={18} />
          Sign Out
        </button>
      </div>
    </aside>
  );
};
