import { useState, type FormEvent } from 'react';
import { apiPost, apiPut } from '../api';
import type { ApiError, Hotel, Me } from '../api';
import { Section, Shell, Table, useGet } from './staffCommon';

type User = {
  id: number; hotel_id: number | null; hotel_name: string | null; role_id: number;
  role_title: string; login: string; last_name: string; first_name: string;
  middle_name: string | null; is_blocked: boolean;
};
type Role = { id: number; title: string };

const input = 'rounded-lg border border-line bg-white px-3 py-2 text-navy focus:outline-none focus:border-fjord';
const btn = 'rounded-lg bg-navy px-4 py-2 text-sm text-white hover:bg-fjord disabled:opacity-50';
const btnSmall = 'rounded-lg border border-line px-3 py-1 text-xs text-navy hover:bg-mist';

const emptyForm = {
  login: '', password: '', last_name: '', first_name: '', middle_name: '', role_id: '', hotel_id: '',
};

export default function SysAdminPage({ me }: { me: Me }) {
  const can = (p: string) => me.rights.includes(p);
  const [tick, setTick] = useState(0);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [form, setForm] = useState(emptyForm);
  const [editId, setEditId] = useState<number | null>(null);

  const users = useGet<User[]>(`/users?r=${tick}`, can('employees.manage'));
  const roles = useGet<Role[]>('/roles', can('roles.manage'));
  const hotels = useGet<Hotel[]>('/hotels');
  const audit = useGet<Record<string, unknown>[]>('/audit', can('audit.read'));
  const auditKeys = audit.data?.[0] ? Object.keys(audit.data[0]) : [];

  const fail = (e: unknown) => { setMessage(''); setError((e as ApiError).message); };
  const ok = (m: string) => { setError(''); setMessage(m); setTick((t) => t + 1); };
  const set = (k: keyof typeof emptyForm, v: string) => setForm({ ...form, [k]: v });

  const startEdit = (u: User) => {
    setEditId(u.id);
    setForm({
      login: u.login, password: '', last_name: u.last_name, first_name: u.first_name,
      middle_name: u.middle_name ?? '', role_id: String(u.role_id),
      hotel_id: u.hotel_id ? String(u.hotel_id) : '',
    });
    setError(''); setMessage('');
  };
  const reset = () => { setEditId(null); setForm(emptyForm); };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (editId === null && !form.password) return setError('Для новой учётной записи нужен пароль');
    const body = {
      login: form.login.trim(),
      last_name: form.last_name.trim(),
      first_name: form.first_name.trim(),
      middle_name: form.middle_name.trim() || null,
      role_id: Number(form.role_id),
      hotel_id: form.hotel_id ? Number(form.hotel_id) : null,
      ...(form.password ? { password: form.password } : {}),
    };
    try {
      if (editId === null) {
        await apiPost('/users', body);
        ok('Сотрудник создан');
      } else {
        await apiPut(`/users/${editId}`, body);
        ok('Учётная запись изменена');
      }
      reset();
    } catch (err) { fail(err); }
  };

  const toggleBlock = async (u: User) => {
    try {
      await apiPost(`/users/${u.id}/${u.is_blocked ? 'unblock' : 'block'}`);
      ok(u.is_blocked ? 'Учётная запись разблокирована' : 'Учётная запись заблокирована');
    } catch (err) { fail(err); }
  };

  return (
    <Shell me={me} title="Системный администратор">
      {(message || error) && (
        <div className={`rounded-xl px-4 py-3 text-sm ${error ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-700'}`}>
          {error || message}
        </div>
      )}

      {can('employees.manage') && (
        <Section title={editId === null ? 'Новый сотрудник' : 'Изменение учётной записи'}>
          <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
            <input className={input} placeholder="Логин *" value={form.login} required
                   onChange={(e) => set('login', e.target.value)} />
            <input className={input} type="password" autoComplete="new-password"
                   placeholder={editId === null ? 'Пароль *' : 'Новый пароль (если нужно сменить)'}
                   value={form.password} onChange={(e) => set('password', e.target.value)} />
            <input className={input} placeholder="Фамилия *" value={form.last_name} required
                   onChange={(e) => set('last_name', e.target.value)} />
            <input className={input} placeholder="Имя *" value={form.first_name} required
                   onChange={(e) => set('first_name', e.target.value)} />
            <input className={input} placeholder="Отчество" value={form.middle_name}
                   onChange={(e) => set('middle_name', e.target.value)} />
            <select className={input} value={form.role_id} required
                    onChange={(e) => set('role_id', e.target.value)}>
              <option value="">Роль *</option>
              {(roles.data ?? []).map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
            <select className={input} value={form.hotel_id}
                    onChange={(e) => set('hotel_id', e.target.value)}>
              <option value="">Без отеля (вся сеть)</option>
              {(hotels.data ?? []).map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}
            </select>
            <div className="flex gap-2">
              <button className={btn}>{editId === null ? 'Создать' : 'Сохранить'}</button>
              {editId !== null && (
                <button type="button" className={btnSmall} onClick={reset}>Отмена</button>
              )}
            </div>
          </form>
        </Section>
      )}

      {can('employees.manage') && (
        <Section title="Сотрудники" state={users}>
          <Table
            head={['Логин', 'ФИО', 'Роль', 'Отель', 'Статус', 'Действия']}
            rows={(users.data ?? []).map((u) => [
              u.login, `${u.last_name} ${u.first_name}`, u.role_title, u.hotel_name ?? '—',
              u.is_blocked ? 'заблокирован' : 'активен',
              <div key={u.id} className="flex gap-2">
                <button className={btnSmall} onClick={() => startEdit(u)}>Изменить</button>
                <button className={btnSmall} onClick={() => toggleBlock(u)}>
                  {u.is_blocked ? 'Разблокировать' : 'Заблокировать'}
                </button>
              </div>,
            ])}
          />
        </Section>
      )}

      {can('audit.read') && (
        <Section title="Журнал событий" state={audit}>
          <Table
            head={auditKeys}
            rows={(audit.data ?? []).slice(0, 50).map((e) => auditKeys.map((k) => String(e[k] ?? '')))}
          />
        </Section>
      )}
    </Shell>
  );
}