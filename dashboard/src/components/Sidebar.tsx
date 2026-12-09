import { NavLink, useLocation, useNavigate, matchPath } from 'react-router-dom';
import { staffLogout } from '../api/client';

export function Sidebar({ admin, onSignOut }: { admin: boolean; onSignOut: () => void }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  return <aside className="workspace-sidebar">
    <nav aria-label="Staff navigation">
      <NavLink to="/dashboard">Monitoring overview</NavLink>
      <NavLink to="/sessions" end>Examinations</NavLink>
      <NavLink to="/sessions/create">Create exam</NavLink>
      <NavLink to="/reports">Reports</NavLink>
      {admin && <><NavLink to="/labs">Laboratories</NavLink><NavLink to="/admin">Staff administration</NavLink></>}
    </nav>
    <button className="btn-secondary" onClick={async () => {
      await staffLogout();
      onSignOut();
      navigate(admin || matchPath('/admin', pathname) ? '/admin' : '/login', { replace: true });
    }}>Sign out</button>
  </aside>;
}
