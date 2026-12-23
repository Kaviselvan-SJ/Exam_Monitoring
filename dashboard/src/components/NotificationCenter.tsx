import React, { useState, useEffect } from 'react';
import { Bell, ShieldAlert, AlertTriangle, Info, CheckCircle2, X } from 'lucide-react';
import { NotificationItem } from '../types';

export const NotificationCenter: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [filter, setFilter] = useState<string>('ALL');
  const [toast, setToast] = useState<NotificationItem | null>(null);

  const [connection, setConnection] = useState('Connecting');
  useEffect(() => {
    const token = localStorage.getItem('staff_token');
    if (!token) return;
    const base = import.meta.env.VITE_WS_BASE_URL || import.meta.env.VITE_API_BASE_URL || '/api/v1';
    const endpoint = new URL(base, window.location.origin);
    endpoint.protocol = ['https:', 'wss:'].includes(endpoint.protocol) ? 'wss:' : 'ws:';
    endpoint.pathname = `${endpoint.pathname.replace(/\/+$/, '')}/ws/notifications`;
    let socket: WebSocket | null = null;
    let reconnect: number | undefined;
    let toastTimer: number | undefined;
    let cursor = '0';
    let caughtUp = false;
    let scope: string | undefined;
    let attempts = 0;
    let stopped = false;

    const connect = () => {
      if (stopped) return;
      endpoint.searchParams.set('after', cursor);
      socket = new WebSocket(endpoint, ['exam-monitoring', token]);
      socket.onmessage = event => {
        if (stopped) return;
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'scope') {
            if (scope && scope !== data.scope) { setNotifications([]); setToast(null); }
            scope = data.scope;
            return;
          }
          if (data.type === 'checkpoint') {
            cursor = data.cursor;
            attempts = 0;
            if (data.caught_up !== false) {
              caughtUp = true;
              setConnection('Live');
            } else {
              setConnection('Loading recent alerts');
            }
            return;
          }
          if (!data.cursor || !data.event_type) return;
          cursor = data.cursor;
          let message = `${data.student_name || 'Candidate'}: ${data.event_type.replace(/_/g, ' ')}`;
          if (data.event_type === 'BLOCKED_APPLICATION_DETECTED') {
            message = `${data.student_name}: restricted application detected (${data.data?.application || 'application'})`;
          } else if (data.event_type === 'BLOCKED_WEBSITE_ACCESS') {
            message = `${data.student_name}: restricted site (${data.data?.domain || 'website'})`;
          } else if (data.event_type === 'EXAM_ENDED') {
            message = `Exam ended: ${data.session_id}`;
          }
          if (data.received_at && Date.parse(data.received_at) - Date.parse(data.timestamp) >= 30_000) {
            message += ' · Delivered after a delay';
          }
          const item: NotificationItem = {
            id: data.cursor, event_type: data.event_type, session_id: data.session_id,
            student_id: data.student_id ?? '', roll_number: data.roll_number ?? '',
            student_name: data.student_name ?? '', timestamp: data.timestamp,
            severity: data.severity, message, read: false, data: data.data,
          };
          setNotifications(previous => previous.some(existing => existing.id === item.id)
            ? previous : [item, ...previous].slice(0, 150));
          if (caughtUp && (item.severity === 'HIGH' || item.severity === 'CRITICAL')) {
            setToast(item);
            window.clearTimeout(toastTimer);
            toastTimer = window.setTimeout(() => setToast(null), 6000);
          }
        } catch (error) {
          console.warn('Invalid notification message', error);
        }
      };
      socket.onclose = event => {
        if (stopped) return;
        if (event.code === 1008) {
          setNotifications([]); setToast(null); setConnection('Access expired'); return;
        }
        setConnection('Reconnecting');
        const delay = Math.min(15000, 1000 * 2 ** attempts) + Math.random() * 400;
        attempts += 1;
        reconnect = window.setTimeout(connect, delay);
      };
      socket.onerror = () => socket?.close();
    };
    connect();
    return () => {
      stopped = true;
      window.clearTimeout(reconnect);
      window.clearTimeout(toastTimer);
      socket?.close();
    };
  }, []);

  const unreadCount = notifications.filter((n) => !n.read).length;

  const filteredNotifications = notifications.filter((n) => {
    if (filter === 'ALL') return true;
    return n.severity === filter;
  });

  const markAllRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  };

  const getSeverityBadge = (severity: string) => {
    switch (severity) {
      case 'CRITICAL':
        return <span style={{ padding: '2px 8px', borderRadius: '12px', background: 'rgba(239,68,68,0.2)', color: '#EF4444', fontSize: '0.7rem', fontWeight: 800 }}>CRITICAL</span>;
      case 'HIGH':
        return <span style={{ padding: '2px 8px', borderRadius: '12px', background: 'rgba(245,158,11,0.2)', color: '#F59E0B', fontSize: '0.7rem', fontWeight: 800 }}>HIGH</span>;
      case 'MEDIUM':
        return <span style={{ padding: '2px 8px', borderRadius: '12px', background: 'rgba(59,130,246,0.2)', color: '#60A5FA', fontSize: '0.7rem', fontWeight: 800 }}>MEDIUM</span>;
      default:
        return <span style={{ padding: '2px 8px', borderRadius: '12px', background: 'rgba(16,185,129,0.2)', color: '#34D399', fontSize: '0.7rem', fontWeight: 800 }}>INFO</span>;
    }
  };

  return (
    <div style={{ position: 'relative' }}>
      {/* Toast Alert */}
      {toast && (
        <div
          style={{
            position: 'fixed',
            bottom: '24px',
            right: '24px',
            zIndex: 9999,
            background: toast.severity === 'CRITICAL' ? '#7F1D1D' : '#78350F',
            color: '#FFF',
            padding: '16px 20px',
            borderRadius: '12px',
            boxShadow: '0 10px 25px rgba(0,0,0,0.5)',
            border: `1px solid ${toast.severity === 'CRITICAL' ? '#EF4444' : '#F59E0B'}`,
            display: 'flex',
            alignItems: 'center',
            gap: '14px',
            maxWidth: '420px',
            animation: 'fadeIn 0.3s ease-in-out',
          }}
        >
          {toast.severity === 'CRITICAL' ? <ShieldAlert size={24} color="#EF4444" /> : <AlertTriangle size={24} color="#F59E0B" />}
          <div style={{ flex: 1 }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 800, textTransform: 'uppercase', color: toast.severity === 'CRITICAL' ? '#F87171' : '#FBBF24' }}>
              ⚠ Real-Time Alert ({toast.severity})
            </div>
            <div style={{ fontSize: '0.85rem', marginTop: '2px', lineHeight: 1.3 }}>{toast.message}</div>
          </div>
          <button aria-label="Dismiss alert" onClick={() => setToast(null)} style={{ background: 'none', border: 'none', color: '#FFF', cursor: 'pointer' }}>
            <X size={16} />
          </button>
        </div>
      )}

      {/* Bell Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        aria-label="Notifications"
        aria-expanded={isOpen}
        style={{
          position: 'relative',
          padding: '8px 12px',
          borderRadius: '8px',
          background: 'rgba(255,255,255,0.05)',
          border: '1px solid rgba(255,255,255,0.1)',
          color: '#FFF',
          cursor: 'pointer',
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
        }}
      >
        <Bell size={18} />
        <span className="alert-connection" role="status">{connection}</span>
        {unreadCount > 0 && (
          <span
            style={{
              position: 'absolute',
              top: '-4px',
              right: '-4px',
              background: '#EF4444',
              color: '#FFF',
              fontSize: '0.7rem',
              fontWeight: 800,
              width: '18px',
              height: '18px',
              borderRadius: '50%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </button>

      {/* Drawer Dropdown */}
      {isOpen && (
        <div className="alert-panel"
          style={{
            position: 'absolute',
            top: '48px',
            right: 0,
            width: 'min(380px, calc(100vw - 24px))',
            maxHeight: '500px',
            background: '#111827',
            border: '1px solid rgba(255,255,255,0.12)',
            borderRadius: '12px',
            boxShadow: '0 20px 40px rgba(0,0,0,0.6)',
            zIndex: 1000,
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
          }}
        >
          <div style={{ padding: '14px 16px', borderBottom: '1px solid rgba(255,255,255,0.08)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h4 style={{ fontSize: '0.9rem', fontWeight: 800, color: '#FFF' }}>Live Notifications</h4>
            {unreadCount > 0 && (
              <button onClick={markAllRead} style={{ background: 'none', border: 'none', color: '#8B5CF6', fontSize: '0.75rem', fontWeight: 700, cursor: 'pointer' }}>
                Mark all read
              </button>
            )}
          </div>

          {/* Filters */}
          <div style={{ display: 'flex', gap: '4px', padding: '8px 12px', background: 'rgba(0,0,0,0.2)', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
            {['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'INFORMATIONAL'].map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                style={{
                  padding: '4px 8px',
                  borderRadius: '6px',
                  border: 'none',
                  background: filter === f ? 'rgba(139,92,246,0.3)' : 'transparent',
                  color: filter === f ? '#A78BFA' : '#9CA3AF',
                  fontSize: '0.65rem',
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                {f}
              </button>
            ))}
          </div>

          {/* List */}
          <div style={{ flex: 1, overflowY: 'auto', padding: '8px' }}>
            {filteredNotifications.length === 0 ? (
              <div style={{ padding: '24px', textAlign: 'center', color: '#6B7280', fontSize: '0.8rem' }}>
                No active notifications in this category.
              </div>
            ) : (
              filteredNotifications.map((item) => (
                <div
                  key={item.id}
                  style={{
                    padding: '12px',
                    borderRadius: '8px',
                    marginBottom: '6px',
                    background: item.read ? 'rgba(255,255,255,0.02)' : 'rgba(139,92,246,0.08)',
                    borderLeft: `3px solid ${
                      item.severity === 'CRITICAL' ? '#EF4444' : item.severity === 'HIGH' ? '#F59E0B' : '#3B82F6'
                    }`,
                    transition: 'all 0.2s ease',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                    {getSeverityBadge(item.severity)}
                    <span style={{ fontSize: '0.65rem', color: '#6B7280' }}>
                      {new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: '#E5E7EB', lineHeight: 1.3 }}>{item.message}</div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};
