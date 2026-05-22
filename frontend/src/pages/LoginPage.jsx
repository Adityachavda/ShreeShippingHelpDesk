import { useMutation } from '@tanstack/react-query';
import { LockKeyhole, ShieldCheck, User } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { api } from '../api/client.js';
import { useAuthStore } from '../stores/authStore.js';

export function LoginPage() {
  const [form, setForm] = useState({ username: '', password: '', remember_me: true });
  const [error, setError] = useState('');
  const setSession = useAuthStore((state) => state.setSession);
  const setUser = useAuthStore((state) => state.setUser);
  const navigate = useNavigate();

  const login = useMutation({
    mutationFn: async () => {
      const tokenResponse = await api.post('/auth/login', form);
      setSession(tokenResponse.data);
      const me = await api.get('/auth/me');
      setUser(me.data);
      return me.data;
    },
    onSuccess: () => navigate('/dashboard'),
    onError: (err) => setError(err.response?.data?.detail || 'Login failed')
  });

  return (
    <div className="grid min-h-screen place-items-center bg-slate-50 px-4">
      <form
        className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-7 shadow-sm"
        onSubmit={(event) => {
          event.preventDefault();
          login.mutate();
        }}
      >
        <div className="mb-6">
          <div className="flex items-center gap-3">
            <div className="grid h-12 w-12 place-items-center rounded-xl bg-brand-600 font-bold text-white">SS</div>
            <div>
              <h1 className="text-xl font-black tracking-tight">Welcome to Shree Shipping Helpdesk Portal</h1>
              <p className="mt-1 text-sm text-slate-500">Use your Business Central credentials.</p>
            </div>
          </div>
        </div>
        {error ? <div className="mb-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div> : null}
        <label className="mb-3 block">
          <span className="text-sm font-medium">Username</span>
          <div className="mt-1 flex items-center gap-2 rounded border border-slate-300 px-3">
            <User size={16} className="text-slate-400" />
            <input
              className="w-full py-2 outline-none"
              value={form.username}
              onChange={(event) => setForm({ ...form, username: event.target.value })}
              autoComplete="username"
            />
          </div>
        </label>
        <label className="mb-3 block">
          <span className="text-sm font-medium">Password</span>
          <div className="mt-1 flex items-center gap-2 rounded border border-slate-300 px-3">
            <LockKeyhole size={16} className="text-slate-400" />
            <input
              className="w-full py-2 outline-none"
              type="password"
              value={form.password}
              onChange={(event) => setForm({ ...form, password: event.target.value })}
              autoComplete="current-password"
            />
          </div>
        </label>
        <label className="mb-5 flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={form.remember_me}
            onChange={(event) => setForm({ ...form, remember_me: event.target.checked })}
          />
          Remember me
        </label>
        <button className="flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-4 py-3 font-bold text-white hover:bg-brand-700" disabled={login.isPending}>
          <ShieldCheck size={18} />
          {login.isPending ? 'Signing in...' : 'Login'}
        </button>
      </form>
    </div>
  );
}
