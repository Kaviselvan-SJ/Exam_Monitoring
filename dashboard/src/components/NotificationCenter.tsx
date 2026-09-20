import React, { useState, useEffect } from 'react';
import { Bell, ShieldAlert, AlertTriangle, Info, CheckCircle2, X } from 'lucide-react';
import { NotificationItem } from '../types';

export const NotificationCenter: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [filter, setFilter] = useState<string>('ALL');
  const [toast, setToast] = useState<NotificationItem | null>(null);

  useEffect(() => {
    // Establish WebSocket Connection
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = (window.location.port === '5173' || window.location.port === '3000' || !window.location.port)
      ? `${window.location.hostname}:8000`
      : window.location.host;
    const wsUrl = `${protocol}//${host}/api/v1/ws/notifications`;


    let ws: WebSocket | null = null;
    let reconnectTimeout: any = null;

    const connectWS = () => {
      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        console.log('[NotificationCenter] Connected to WebSocket notification stream.');
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'pong') return;

          let msg = `${data.student_name} (${data.roll_number}): ${data.event_type}`;
          if (data.event_type === 'BLOCKED_APPLICATION_DETECTED') {
            msg = `Blocked Application (${data.data?.application || 'prohibited app'}) launched by ${data.student_name} (${data.roll_number})`;
          } else if (data.event_type === 'BLOCKED_WEBSITE_ACCESS') {
            msg = `Blocked Website (${data.data?.domain || 'prohibited url'}) accessed by ${data.student_name} (${data.roll_number})`;
          } else if (data.event_type === 'EXAM_ENDED') {
            msg = `Exam session ended for ${data.student_name} (${data.roll_number}) [Reason: ${data.data?.reason || 'Completed'}]`;
          }

          const newItem: NotificationItem = {
            id: `NOTIF-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`,
            event_type: data.event_type,
            session_id: data.session_id,
            student_id: data.student_id,
            roll_number: data.roll_number,
            student_name: data.student_name,
            timestamp: data.timestamp || new Date().toISOString(),
            severity: data.severity || 'HIGH',
            message: msg,
            read: false,
            data: data.data,
          };

          setNotifications((prev) => [newItem, ...prev]);

          // Show Toast for CRITICAL / HIGH
          if (newItem.severity === 'CRITICAL' || newItem.severity === 'HIGH') {
            setToast(newItem);
            setTimeout(() => {
              setToast(null);
            }, 6000);
          }
        } catch (err) {
          console.error('Error parsing notification event:', err);
        }
      };

      ws.onclose = () => {
        reconnectTimeout = setTimeout(connectWS, 4000);
      };

      ws.onerror = (err) => {
        console.warn('[NotificationCenter] WebSocket error:', err);
        ws?.close();
      };
    };

    connectWS();

    return () => {
      if (reconnectTimeout) clearTimeout(reconnectTimeout);
      if (ws) ws.close();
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
          <button onClick={() => setToast(null)} style={{ background: 'none', border: 'none', color: '#FFF', cursor: 'pointer' }}>
            <X size={16} />
          </button>
        </div>
      )}

      {/* Bell Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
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
        <div
          style={{
            position: 'absolute',
            top: '48px',
            right: 0,
            width: '380px',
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
