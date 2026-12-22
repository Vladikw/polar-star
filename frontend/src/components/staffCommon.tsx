import { type ReactNode, useEffect, useState } from 'react';
import { apiGet, ApiError, logout } from '../api';
import type { Me } from '../api';

export function go(path: string) {
  window.location.assign(path);
}

export function useGet<T>(path: string, enabled = true) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(enabled);

  useEffect(() => {
    if (!enabled) return;
    setLoading(true);
    setError('');
    apiGet<T>(path)
      .then(setData)
      .catch((e: ApiError) =>
        setError(e.status === 403 ? 'Нет доступа' : e.status === 401 ? 'Нужно войти' : e.message),
      )
      .finally(() => setLoading(false));
  }, [path, enabled]);

  return { data, error, loading };
}

export function Shell({ me, title, children }: { me: Me; title: string; children: ReactNode }) {
  return (
    <div className="min-h-screen bg-snow text-ink font-body">
      <header className="border-b border-line bg-white">
        <div className="wrapper flex items-center justify-between py-4">
          <div>
            <h1 className="font-dela text-xl text-navy">{title}</h1>
            <p className="text-sm text-muted">
              {me.last_name} {me.first_name} · {me.role_title}
            </p>
          </div>
          <button
            className="rounded-lg border border-line px-4 py-2 text-sm text-navy hover:bg-mist"
            onClick={async () => {
              await logout().catch(() => {});
              go('/login');
            }}
          >
            Выйти
          </button>
        </div>
      </header>
      <main className="wrapper grid gap-6 py-8">{children}</main>
    </div>
  );
}

export function Section({
  title,
  state,
  children,
}: {
  title: string;
  state?: { loading: boolean; error: string };
  children?: ReactNode;
}) {
  return (
    <section className="card-shadow rounded-2xl bg-white p-6">
      <h2 className="mb-4 text-lg font-semibold text-navy">{title}</h2>
      {state?.loading && <p className="text-muted">Загрузка…</p>}
      {state?.error && <p className="text-red-600">{state.error}</p>}
      {!state?.loading && !state?.error && children}
    </section>
  );
}

export function Table({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-line text-muted">
            {head.map((h, i) => (
              <th key={i} className="px-3 py-2 font-medium">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-line/40">
              {r.map((c, j) => (
                <td key={j} className="px-3 py-2">{c}</td>
              ))}
            </tr>
          ))}
          {rows.length === 0 && (
            <tr><td colSpan={head.length} className="px-3 py-4 text-muted">Нет данных</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

export const day = (s: string) => s?.slice(0, 10).split('-').reverse().join('.');