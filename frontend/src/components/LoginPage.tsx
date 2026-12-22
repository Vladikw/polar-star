import { useState, type FormEvent } from 'react';

import { login, HOME } from '../api';
import type { ApiError } from '../api';

import { go } from './staffCommon';

const input =
  'rounded-lg border border-line bg-white px-3 py-2 text-navy focus:outline-none focus:border-fjord';

export default function LoginPage() {
  const [loginValue, setLoginValue] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();

    setError('');
    setBusy(true);

    try {
      const me = await login(loginValue.trim(), password);
      go(HOME[me.role_code]);
    } catch (err) {
      const apiError = err as ApiError;

      setError(
        apiError.status === 401
          ? 'Неверный логин или пароль'
          : apiError.status === 403
            ? 'Доступ запрещён'
            : apiError.message || 'Не удалось выполнить вход',
      );

      setBusy(false);
    }
  };

  return (
    <div className="grid min-h-screen place-items-center bg-snow font-body text-ink">
      <form
        onSubmit={submit}
        className="card-shadow grid w-full max-w-sm gap-4 rounded-2xl bg-white p-8"
      >
        <div>
          <h1 className="font-dela text-2xl text-navy">Полярная звезда</h1>
          <p className="text-sm text-muted">Вход для сотрудников</p>
        </div>

        <input
          className={input}
          placeholder="Логин"
          value={loginValue}
          onChange={(e) => setLoginValue(e.target.value)}
          autoFocus
          required
        />

        <input
          className={input}
          type="password"
          placeholder="Пароль"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />

        {error && (
          <p className="text-sm text-red-600" role="alert">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={busy}
          className="rounded-lg bg-navy px-4 py-2 text-white hover:bg-fjord disabled:opacity-50"
        >
          {busy ? 'Вход…' : 'Войти'}
        </button>
      </form>
    </div>
  );
}