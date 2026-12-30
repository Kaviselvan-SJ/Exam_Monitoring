import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { NotificationCenter } from './NotificationCenter';
import { staffHeartbeat, type StaffIdentity } from '../api/client';

export function Navbar({ actor }: { actor: StaffIdentity | null }) {
  useEffect(() => {
    if (!actor) return;
    void staffHeartbeat();
    const heartbeat = window.setInterval(() => void staffHeartbeat(), 45000);
    return () => window.clearInterval(heartbeat);
  }, [actor]);
  return <header className="workspace-top">
    <Link to="/dashboard"><ShieldCheck size={21} /> <strong>Exam Monitoring</strong></Link>
    {actor && <div className="workspace-account">
      <NotificationCenter />
      <div><strong>{actor.name}</strong><small>{actor.role === 'ADMIN' ? 'Administrator' : 'Staff'} / {actor.email}</small></div>
    </div>}
  </header>;
}
