import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Building2, FolderTree, Save, Shield, Users } from 'lucide-react';
import { useState } from 'react';

import { api } from '../api/client.js';

export function AdminPage() {
  const queryClient = useQueryClient();
  const [category, setCategory] = useState({ name: '', sla_hours: 24 });
  const [newUser, setNewUser] = useState({ username: '', full_name: '', role: 'Employee', branch: '', password: '' });
  const [department, setDepartment] = useState('');
  const [branch, setBranch] = useState('');
  const [sla, setSla] = useState({ priority: 'Low', response_hours: 4 });
  const categories = useQuery({ queryKey: ['categories'], queryFn: async () => (await api.get('/admin/categories')).data });
  const departments = useQuery({ queryKey: ['departments'], queryFn: async () => (await api.get('/admin/departments')).data });
  const branches = useQuery({ queryKey: ['branches'], queryFn: async () => (await api.get('/admin/branches')).data });
  const slas = useQuery({ queryKey: ['priority-slas'], queryFn: async () => (await api.get('/admin/priority-slas')).data });
  const users = useQuery({ queryKey: ['admin-users'], queryFn: async () => (await api.get('/admin/users')).data });
  const refresh = () => {
    queryClient.invalidateQueries();
  };
  const createCategory = useMutation({ mutationFn: async () => api.post('/admin/categories', category), onSuccess: refresh });
  const createDepartment = useMutation({ mutationFn: async () => api.post('/admin/departments', { name: department }), onSuccess: refresh });
  const createBranch = useMutation({ mutationFn: async () => api.post('/admin/branches', { name: branch }), onSuccess: refresh });
  const saveSla = useMutation({ mutationFn: async (payload = sla) => api.post('/admin/priority-slas', payload), onSuccess: refresh });
  const updateUser = useMutation({ mutationFn: async ({ id, values }) => api.patch(`/admin/users/${id}`, values), onSuccess: refresh });
  const createUser = useMutation({ mutationFn: async () => api.post('/admin/users', newUser), onSuccess: refresh });
  const remove = useMutation({ mutationFn: async (url) => api.delete(url), onSuccess: refresh });
  const rename = useMutation({ mutationFn: async ({ url, data }) => api.patch(url, data), onSuccess: refresh });

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-wide text-brand-600">Control Center</p>
        <h1 className="mt-1 text-3xl font-black tracking-tight">Admin</h1>
        <p className="mt-1 text-sm text-slate-500">Manage users, roles, categories, departments and support settings.</p>
      </div>
      <div className="grid gap-4 lg:grid-cols-3">
        <section className="premium-panel p-5 lg:col-span-2">
          <h2 className="flex items-center gap-2 font-bold"><Users size={18} className="text-brand-600" /> Users & Roles</h2>
          <div className="mt-4 grid gap-2 md:grid-cols-[1fr_1fr_150px_150px_150px_auto]">
            <input className="soft-input" placeholder="Username" value={newUser.username} onChange={(e) => setNewUser({ ...newUser, username: e.target.value })} />
            <input className="soft-input" placeholder="Full name" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} />
            <select className="soft-input" value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}>
              {['Employee', 'IT Team', 'IT Admin', 'Management'].map((role) => <option key={role}>{role}</option>)}
            </select>
            <select className="soft-input" value={newUser.branch} onChange={(e) => setNewUser({ ...newUser, branch: e.target.value })}>
              <option value="">Branch</option>
              {branches.data?.map((item) => <option key={item.id}>{item.name}</option>)}
            </select>
            <input className="soft-input" placeholder="Password" type="password" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} disabled={newUser.role === 'Employee'} />
            <button className="rounded-xl bg-brand-600 px-4 font-bold text-white" onClick={() => createUser.mutate()}>Add</button>
          </div>
          <div className="mt-4 overflow-hidden rounded-2xl border border-slate-100 dark:border-slate-800">
            <table className="w-full min-w-[680px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800">
                <tr><th className="px-4 py-3">User</th><th className="px-4 py-3">Login Username</th><th className="px-4 py-3">Role</th><th className="px-4 py-3">Branch</th><th className="px-4 py-3">Password</th><th className="px-4 py-3">Status</th></tr>
              </thead>
              <tbody>
                {users.data?.map((item) => (
                  <tr className="border-t border-slate-100 dark:border-slate-800" key={item.id}>
                    <td className="px-4 py-3 font-semibold">{item.full_name || item.username}</td>
                    <td className="px-4 py-3">
                      <button className="rounded-xl bg-blue-50 px-3 py-2 text-xs font-bold text-blue-700 dark:bg-blue-950/40 dark:text-blue-200" onClick={() => {
                        const username = prompt('Login username', item.username);
                        if (username && username !== item.username) updateUser.mutate({ id: item.id, values: { username } });
                      }}>{item.username}</button>
                    </td>
                    <td className="px-4 py-3">
                      <select className="soft-input" value={item.role} onChange={(e) => updateUser.mutate({ id: item.id, values: { role: e.target.value } })}>
                        {['Employee', 'IT Team', 'IT Admin', 'Management'].map((role) => <option key={role}>{role}</option>)}
                      </select>
                    </td>
                    <td className="px-4 py-3">
                      <select className="soft-input" value={item.branch || ''} onChange={(e) => updateUser.mutate({ id: item.id, values: { branch: e.target.value } })}>
                        <option value="">-</option>
                        {branches.data?.map((branch) => <option key={branch.id}>{branch.name}</option>)}
                      </select>
                    </td>
                    <td className="px-4 py-3">
                      {item.role !== 'Employee' ? (
                        <button className="rounded-xl bg-slate-100 px-3 py-2 text-xs font-bold dark:bg-slate-800" onClick={() => {
                          const password = prompt('New password for ' + (item.full_name || item.username));
                          if (password) updateUser.mutate({ id: item.id, values: { password } });
                        }}>Change</button>
                      ) : <span className="text-xs text-slate-400">BC Auth</span>}
                    </td>
                    <td className="px-4 py-3">
                      <button className="rounded-xl bg-slate-100 px-3 py-2 font-bold dark:bg-slate-800" onClick={() => updateUser.mutate({ id: item.id, values: { is_active: !item.is_active } })}>{item.is_active ? 'Active' : 'Disabled'}</button>
                    </td>
                  </tr>
                )) || <tr><td className="px-4 py-5 text-slate-500" colSpan="6">No users loaded.</td></tr>}
              </tbody>
            </table>
          </div>
        </section>
        <section className="premium-panel p-5">
          <h2 className="flex items-center gap-2 font-bold"><Shield size={18} className="text-brand-600" /> Roles</h2>
          <div className="mt-4 space-y-2 text-sm">
            {['Employee', 'IT Team', 'IT Admin', 'Management'].map((role) => (
              <div key={role} className="rounded-2xl bg-slate-50 p-3 font-semibold dark:bg-slate-800">{role}</div>
            ))}
          </div>
        </section>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="premium-panel p-5">
          <h2 className="flex items-center gap-2 font-bold"><FolderTree size={18} className="text-brand-600" /> Categories</h2>
          <div className="mt-4 grid gap-2 sm:grid-cols-[1fr_120px_auto]">
            <input className="soft-input" placeholder="Category name" value={category.name} onChange={(e) => setCategory({ ...category, name: e.target.value })} />
            <input className="soft-input" type="number" value={category.sla_hours} onChange={(e) => setCategory({ ...category, sla_hours: Number(e.target.value) })} />
            <button className="rounded-2xl bg-slate-950 px-4 font-bold text-white" onClick={() => createCategory.mutate()}><Save size={16} /></button>
          </div>
          <div className="mt-4 space-y-2 text-sm">
            {categories.data?.map((item) => (
              <div key={item.id} className="flex items-center justify-between rounded-xl bg-slate-50 p-3 dark:bg-slate-800">
                <span>{item.name} - {item.sla_hours}h SLA</span>
                <div className="flex gap-2">
                  <button className="text-xs font-bold text-brand-700" onClick={() => rename.mutate({ url: `/admin/categories/${item.id}`, data: { name: item.name, sla_hours: Number(prompt('SLA hours', item.sla_hours) || item.sla_hours) } })}>Edit</button>
                  <button className="text-xs font-bold text-rose-600" onClick={() => remove.mutate(`/admin/categories/${item.id}`)}>Delete</button>
                </div>
              </div>
            )) || <p className="text-slate-500">No categories loaded.</p>}
          </div>
        </section>
        <section className="premium-panel p-5">
          <h2 className="font-bold">Departments</h2>
          <div className="mt-4 flex gap-2">
            <input className="soft-input flex-1" placeholder="Department name" value={department} onChange={(e) => setDepartment(e.target.value)} />
            <button className="rounded-2xl bg-slate-950 px-4 font-bold text-white" onClick={() => createDepartment.mutate()}><Save size={16} /></button>
          </div>
          <div className="mt-4 space-y-2 text-sm">
            {departments.data?.map((item) => (
              <div key={item.id} className="flex items-center justify-between rounded-xl bg-slate-50 p-3 dark:bg-slate-800">
                <span>{item.name}</span>
                <div className="flex gap-2">
                  <button className="text-xs font-bold text-brand-700" onClick={() => rename.mutate({ url: `/admin/departments/${item.id}`, data: { name: prompt('Department name', item.name) || item.name } })}>Edit</button>
                  <button className="text-xs font-bold text-rose-600" onClick={() => remove.mutate(`/admin/departments/${item.id}`)}>Delete</button>
                </div>
              </div>
            )) || <p className="text-slate-500">No departments loaded.</p>}
          </div>
        </section>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="premium-panel p-5">
          <h2 className="flex items-center gap-2 font-bold"><Building2 size={18} className="text-brand-600" /> Branches</h2>
          <div className="mt-4 flex gap-2">
            <input className="soft-input flex-1" placeholder="Branch name" value={branch} onChange={(e) => setBranch(e.target.value)} />
            <button className="rounded-2xl bg-slate-950 px-4 font-bold text-white" onClick={() => createBranch.mutate()}><Save size={16} /></button>
          </div>
          <div className="mt-4 space-y-2 text-sm">{branches.data?.map((item) => (
            <div className="flex items-center justify-between rounded-xl bg-slate-50 p-3 dark:bg-slate-800" key={item.id}>
              <span>{item.name}</span>
              <div className="flex gap-2">
                <button className="text-xs font-bold text-brand-700" onClick={() => rename.mutate({ url: `/admin/branches/${item.id}`, data: { name: prompt('Branch name', item.name) || item.name } })}>Edit</button>
                <button className="text-xs font-bold text-rose-600" onClick={() => remove.mutate(`/admin/branches/${item.id}`)}>Delete</button>
              </div>
            </div>
          ))}</div>
        </section>
        <section className="premium-panel p-5">
          <h2 className="font-bold">Priority SLA Hours</h2>
          <div className="mt-4 grid gap-2 sm:grid-cols-[1fr_120px_auto]">
            <select className="soft-input" value={sla.priority} onChange={(e) => setSla({ ...sla, priority: e.target.value })}>{['Low', 'Medium', 'High', 'Critical'].map((x) => <option key={x}>{x}</option>)}</select>
            <input className="soft-input" type="number" value={sla.response_hours} onChange={(e) => setSla({ ...sla, response_hours: Number(e.target.value) })} />
            <button className="rounded-2xl bg-slate-950 px-4 font-bold text-white" onClick={() => saveSla.mutate()}><Save size={16} /></button>
          </div>
          <div className="mt-4 space-y-2 text-sm">{slas.data?.map((item) => (
            <div className="flex items-center justify-between rounded-xl bg-slate-50 p-3 dark:bg-slate-800" key={item.id}>
              <span>{item.priority}: {item.response_hours} hrs</span>
              <div className="flex gap-2">
                <button className="text-xs font-bold text-brand-700" onClick={() => saveSla.mutate({ priority: item.priority, response_hours: Number(prompt('Hours', item.response_hours) || item.response_hours) })}>Edit</button>
                <button className="text-xs font-bold text-rose-600" onClick={() => remove.mutate(`/admin/priority-slas/${item.id}`)}>Delete</button>
              </div>
            </div>
          ))}</div>
        </section>
      </div>
    </div>
  );
}
