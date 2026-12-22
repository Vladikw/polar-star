import { useEffect, useState } from 'react';
import { getMe, HOME } from '../api';
import type { Me } from '../api';

import { go } from './staffCommon';
import LoginPage from './LoginPage';
import AdminPage from './AdminPage';
import ManagerPage from './ManagerPage';
import SysAdminPage from './SysAdminPage';

export const STAFF_PATHS = ['/login', '/admin', '/manager', '/sysadmin'];

export default function StaffApp() {
  const path = window.location.pathname;
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(path !== '/login');

  useEffect(() => {
    if (path === '/login') return;
    getMe()
      .then(setMe)
      .catch(() => go('/login'))
      .finally(() => setLoading(false));
  }, [path]);

  if (path === '/login') return <LoginPage />;
  if (loading || !me) return <p className="p-8">Загрузка…</p>;

  // чужая страница: перенаправляем на свою
  const expected = HOME[me.role_code];
  if (path !== expected) {
    go(expected);
    return null;
  }

  if (me.role_code === 'admin') return <AdminPage me={me} />;
  if (me.role_code === 'manager') return <ManagerPage me={me} />;
  return <SysAdminPage me={me} />;
}