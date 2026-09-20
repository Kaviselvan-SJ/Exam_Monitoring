import React, { useEffect, useState } from 'react';
import {
  Users,
  UserCheck,
  UserX,
  Radio,
  Calendar,
  GraduationCap,
  Plus,
  RefreshCw,
  ShieldCheck,
  Shield,
  CheckCircle2,
  XCircle,
  Clock,
  Activity,
  UserPlus,
} from 'lucide-react';
import { AdminDashboardData, StaffUser } from '../types';
import { fetchAdminDashboard, createStaffUser, updateStaffUser } from '../api/client';

export const AdminDashboard: React.FC = () => {
  const [data, setData] = useState<AdminDashboardData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [showCreateModal, setShowCreateModal] = useState<boolean>(false);

  // Form State for creating staff
  const [name, setName] = useState('');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<'STAFF' | 'ADMIN'>('STAFF');
  const [department, setDepartment] = useState('Computer Science & Engineering');
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [createSuccess, setCreateSuccess] = useState<string | null>(null);

  // Action status
  const [actionLoadingId, setActionLoadingId] = useState<string | null>(null);

  const loadDashboard = async (isManualRefresh = false) => {
    if (isManualRefresh) setRefreshing(true);
    const res = await fetchAdminDashboard();
    if (res) {
      setData(res);
    }
    setLoading(false);
    if (isManualRefresh) setRefreshing(false);
  };

  useEffect(() => {
    loadDashboard();
    // Auto-refresh presence every 15 seconds
    const interval = setInterval(() => {
      loadDashboard(false);
    }, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleToggleStatus = async (staff: StaffUser) => {
    setActionLoadingId(staff.staff_id);
    try {
      await updateStaffUser(staff.staff_id, {
        is_active: !staff.is_active,
      });
      await loadDashboard(false);
    } catch (err: any) {
      alert('Failed to update staff status: ' + (err.response?.data?.detail || err.message));
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleCreateStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setCreateError(null);
    setCreateSuccess(null);

    try {
      await createStaffUser({
        name,
        username,
        email,
        password,
        role,
        department,
      });
      setCreateSuccess(`Account for ${name} (${username}) created successfully!`);
      // Clear form
      setName('');
      setUsername('');
      setEmail('');
      setPassword('');
      await loadDashboard(false);
      setTimeout(() => {
        setShowCreateModal(false);
        setCreateSuccess(null);
      }, 1500);
    } catch (err: any) {
      const msg = err.response?.data?.detail || err.message || 'Failed to create staff account';
      setCreateError(msg);
    } finally {
      setCreating(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '28px', maxWidth: '1400px', margin: '0 auto', paddingBottom: '40px' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Shield size={26} color="#6366F1" /> Overall System Administration & Staff Monitoring
          </h1>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Real-time staff presence tracking, credential provisioning, and session oversight.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            className="btn-secondary"
            onClick={() => loadDashboard(true)}
            disabled={refreshing}
            style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 16px' }}
          >
            <RefreshCw size={16} className={refreshing ? 'animate-spin' : ''} />
            {refreshing ? 'Refreshing...' : 'Live Refresh'}
          </button>
          <button
            className="btn-primary"
            onClick={() => setShowCreateModal(true)}
            style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 18px' }}
          >
            <UserPlus size={16} /> Provision New Staff Account
          </button>
        </div>
      </div>

      {/* Metric Cards Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
        <div className="glass-card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Total Staff</span>
            <Users size={18} color="#818CF8" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#F8FAFC' }}>
            {loading ? '...' : (data?.total_staff ?? 0)}
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Registered proctors & admins</span>
        </div>

        <div className="glass-card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '8px', borderLeft: '4px solid #10B981' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#34D399', textTransform: 'uppercase' }}>Online Right Now</span>
            <Radio size={18} color="#10B981" className="animate-pulse" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#34D399' }}>
            {loading ? '...' : (data?.currently_logged_in_staff ?? 0)}
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Heartbeat active within 5m</span>
        </div>

        <div className="glass-card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Active Accounts</span>
            <UserCheck size={18} color="#38BDF8" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#38BDF8' }}>
            {loading ? '...' : (data?.active_staff ?? 0)}
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Authorized for proctoring</span>
        </div>

        <div className="glass-card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Inactive / Disabled</span>
            <UserX size={18} color="#94A3B8" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#94A3B8' }}>
            {loading ? '...' : (data?.inactive_staff ?? 0)}
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Access revoked</span>
        </div>

        <div className="glass-card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Active Exam Sessions</span>
            <Calendar size={18} color="#F59E0B" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#FBBF24' }}>
            {loading ? '...' : (data?.active_exam_sessions ?? 0)}
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>In progress across campus</span>
        </div>

        <div className="glass-card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Total Enrolled Students</span>
            <GraduationCap size={18} color="#A78BFA" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#C084FC' }}>
            {loading ? '...' : (data?.total_students ?? 0)}
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Tracked in system</span>
        </div>
      </div>

      {/* Staff Members Management Table */}
      <div className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
          <h2 style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Users size={20} color="#818CF8" /> Staff Members & Presence Monitoring
          </h2>
          <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
            Presence automatically times out if no heartbeat is received for 5 minutes.
          </span>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)', color: 'var(--text-muted)', fontSize: '0.72rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                <th style={{ padding: '12px 14px' }}>Staff ID / Username</th>
                <th style={{ padding: '12px 14px' }}>Name & Email</th>
                <th style={{ padding: '12px 14px' }}>Role</th>
                <th style={{ padding: '12px 14px' }}>Department</th>
                <th style={{ padding: '12px 14px' }}>Account Status</th>
                <th style={{ padding: '12px 14px' }}>Live Presence</th>
                <th style={{ padding: '12px 14px' }}>Last Seen</th>
                <th style={{ padding: '12px 14px' }}>Active Session</th>
                <th style={{ padding: '12px 14px', textAlign: 'center' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={9} style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>
                    Loading staff directory...
                  </td>
                </tr>
              ) : !data?.staff_members || data.staff_members.length === 0 ? (
                <tr>
                  <td colSpan={9} style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>
                    No staff records found in database.
                  </td>
                </tr>
              ) : (
                data.staff_members.map((staff) => (
                  <tr
                    key={staff.staff_id}
                    style={{
                      borderBottom: '1px solid rgba(255,255,255,0.04)',
                      transition: 'background-color 0.15s',
                    }}
                  >
                    <td style={{ padding: '14px', fontFamily: 'monospace', color: '#93C5FD', fontWeight: 600 }}>
                      <div>{staff.username || staff.staff_id}</div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{staff.staff_id}</div>
                    </td>
                    <td style={{ padding: '14px' }}>
                      <div style={{ fontWeight: 700, color: '#FFF' }}>{staff.name}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{staff.email}</div>
                    </td>
                    <td style={{ padding: '14px' }}>
                      <span
                        style={{
                          padding: '3px 8px',
                          borderRadius: '12px',
                          fontSize: '0.7rem',
                          fontWeight: 700,
                          backgroundColor: staff.role === 'ADMIN' ? 'rgba(139, 92, 246, 0.2)' : 'rgba(59, 130, 246, 0.15)',
                          color: staff.role === 'ADMIN' ? '#C084FC' : '#60A5FA',
                          border: `1px solid ${staff.role === 'ADMIN' ? 'rgba(139, 92, 246, 0.4)' : 'rgba(59, 130, 246, 0.3)'}`,
                        }}
                      >
                        {staff.role}
                      </span>
                    </td>
                    <td style={{ padding: '14px', color: 'var(--text-secondary)' }}>
                      {staff.department || 'General'}
                    </td>
                    <td style={{ padding: '14px' }}>
                      <span
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '6px',
                          color: staff.is_active ? '#34D399' : '#94A3B8',
                          fontWeight: 600,
                        }}
                      >
                        {staff.is_active ? <CheckCircle2 size={14} /> : <XCircle size={14} />}
                        {staff.is_active ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td style={{ padding: '14px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span
                          style={{
                            width: '9px',
                            height: '9px',
                            borderRadius: '50%',
                            backgroundColor: staff.is_online ? '#10B981' : '#64748B',
                            boxShadow: staff.is_online ? '0 0 8px #10B981' : 'none',
                          }}
                        />
                        <span style={{ fontWeight: 600, color: staff.is_online ? '#34D399' : 'var(--text-muted)' }}>
                          {staff.is_online ? 'Online' : 'Offline'}
                        </span>
                      </div>
                    </td>
                    <td style={{ padding: '14px', color: 'var(--text-secondary)', fontSize: '0.8rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <Clock size={12} color="var(--text-muted)" />
                        {staff.last_seen_relative || 'Never'}
                      </div>
                    </td>
                    <td style={{ padding: '14px', color: '#E2E8F0', fontSize: '0.8rem' }}>
                      {staff.current_session_name || (
                        <span style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>None active</span>
                      )}
                    </td>
                    <td style={{ padding: '14px', textAlign: 'center' }}>
                      <button
                        onClick={() => handleToggleStatus(staff)}
                        disabled={actionLoadingId === staff.staff_id}
                        style={{
                          padding: '6px 12px',
                          borderRadius: '6px',
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                          backgroundColor: staff.is_active ? 'rgba(239, 68, 68, 0.1)' : 'rgba(16, 185, 129, 0.1)',
                          border: `1px solid ${staff.is_active ? 'rgba(239, 68, 68, 0.3)' : 'rgba(16, 185, 129, 0.3)'}`,
                          color: staff.is_active ? '#F87171' : '#34D399',
                          transition: 'all 0.15s',
                        }}
                      >
                        {actionLoadingId === staff.staff_id
                          ? 'Updating...'
                          : staff.is_active
                          ? 'Deactivate'
                          : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent System & Audit Activity */}
      {data?.recent_activity && data.recent_activity.length > 0 && (
        <div className="glass-card" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Activity size={20} color="#38BDF8" /> Recent Administrative & Proctoring Activity
          </h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {data.recent_activity.map((act) => (
              <div
                key={act.id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '12px 16px',
                  background: 'rgba(255,255,255,0.02)',
                  borderRadius: '8px',
                  border: '1px solid rgba(255,255,255,0.04)',
                  fontSize: '0.84rem',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{ fontWeight: 700, color: '#A78BFA' }}>{act.action}</span>
                  <span style={{ color: '#F1F5F9' }}>{act.details}</span>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>by {act.actor}</span>
                </div>
                <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem', fontFamily: 'monospace' }}>
                  {new Date(act.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Modal for Provisioning New Staff */}
      {showCreateModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(0, 0, 0, 0.75)',
            backdropFilter: 'blur(6px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '20px',
          }}
        >
          <div
            className="glass-card"
            style={{
              width: '100%',
              maxWidth: '540px',
              padding: '32px',
              border: '1px solid rgba(255, 255, 255, 0.15)',
              position: 'relative',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#FFF', display: 'flex', alignItems: 'center', gap: '10px' }}>
                <UserPlus size={22} color="#6366F1" /> Provision Staff Account
              </h2>
              <button
                onClick={() => setShowCreateModal(false)}
                style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', fontSize: '1.2rem' }}
              >
                ✕
              </button>
            </div>

            {createError && (
              <div style={{ padding: '12px 14px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px', color: '#F87171', fontSize: '0.82rem', marginBottom: '16px' }}>
                {createError}
              </div>
            )}

            {createSuccess && (
              <div style={{ padding: '12px 14px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '8px', color: '#34D399', fontSize: '0.82rem', marginBottom: '16px' }}>
                {createSuccess}
              </div>
            )}

            <form onSubmit={handleCreateStaff} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '6px' }}>
                  Full Name *
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Dr. Robert Vance"
                  style={{ width: '100%', padding: '10px 12px', background: '#1E293B', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '8px', color: '#F8FAFC', outline: 'none' }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '6px' }}>
                    Username *
                  </label>
                  <input
                    type="text"
                    required
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="e.g. rvance"
                    style={{ width: '100%', padding: '10px 12px', background: '#1E293B', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '8px', color: '#F8FAFC', outline: 'none' }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '6px' }}>
                    Institutional Email *
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="e.g. rvance@univ.edu"
                    style={{ width: '100%', padding: '10px 12px', background: '#1E293B', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '8px', color: '#F8FAFC', outline: 'none' }}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '6px' }}>
                    Initial Password *
                  </label>
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Min. 8 characters"
                    style={{ width: '100%', padding: '10px 12px', background: '#1E293B', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '8px', color: '#F8FAFC', outline: 'none' }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '6px' }}>
                    Assigned Role *
                  </label>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value as 'STAFF' | 'ADMIN')}
                    style={{
                      width: '100%',
                      padding: '10px 12px',
                      backgroundColor: '#1E293B',
                      border: '1px solid rgba(255,255,255,0.15)',
                      borderRadius: '8px',
                      color: '#F8FAFC',
                      fontWeight: 600,
                      outline: 'none',
                    }}
                  >
                    <option value="STAFF" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                      STAFF — Exam Proctor
                    </option>
                    <option value="ADMIN" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                      ADMIN — System Administrator
                    </option>
                  </select>
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '6px' }}>
                  Department / Unit
                </label>
                <input
                  type="text"
                  value={department}
                  onChange={(e) => setDepartment(e.target.value)}
                  placeholder="e.g. Computer Science, Mathematics"
                  style={{ width: '100%', padding: '10px 12px', background: '#1E293B', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '8px', color: '#F8FAFC', outline: 'none' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '12px' }}>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setShowCreateModal(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={creating}
                >
                  {creating ? 'Provisioning...' : 'Create Account'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
