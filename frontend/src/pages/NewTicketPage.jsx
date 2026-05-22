import { useMutation, useQuery } from '@tanstack/react-query';
import { CloudUpload, FileText, Loader2, Paperclip, Sparkles } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { api } from '../api/client.js';

export function NewTicketPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    subject: '',
    description: '',
    category_id: 1,
    priority: 'Medium',
    branch: ''
  });
  const [files, setFiles] = useState([]);
  const { data: categories = [] } = useQuery({
    queryKey: ['categories'],
    queryFn: async () => (await api.get('/admin/categories')).data
  });
  useEffect(() => {
    if (categories.length && !categories.some((category) => category.id === form.category_id)) {
      setForm((current) => ({ ...current, category_id: categories[0].id }));
    }
  }, [categories, form.category_id]);
  const createTicket = useMutation({
    mutationFn: async () => {
      const ticket = (await api.post('/tickets', form)).data;
      for (const file of files) {
        const data = new FormData();
        data.append('file', file);
        await api.post(`/tickets/${ticket.id}/attachments`, data, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
      }
      return ticket;
    },
    onSuccess: (ticket) => navigate(`/tickets/${ticket.id}`)
  });
  function handlePaste(event) {
    const pastedFiles = Array.from(event.clipboardData?.files || []).filter((file) => file.type.startsWith('image/'));
    if (pastedFiles.length) {
      setFiles((current) => [...current, ...pastedFiles]);
    }
  }

  return (
    <div className="mx-auto max-w-5xl">
      <div className="mb-6 flex items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-600">New Request</p>
          <h1 className="mt-1 text-3xl font-black tracking-tight">Create Ticket</h1>
          <p className="mt-1 text-sm text-slate-500">Add context, category, priority and supporting screenshots in one flow.</p>
        </div>
        <div className="hidden rounded-3xl bg-gradient-to-br from-brand-600 to-violet-600 p-4 text-white shadow-xl shadow-brand-500/25 sm:block">
          <Sparkles size={26} />
        </div>
      </div>
      <form
        className="premium-panel space-y-6 p-6"
        onSubmit={(event) => {
          event.preventDefault();
          createTicket.mutate();
        }}
      >
        <label className="block">
          <span className="text-sm font-bold">Subject</span>
          <input className="soft-input mt-2 w-full" value={form.subject} onChange={(event) => setForm({ ...form, subject: event.target.value })} placeholder="Short summary of the issue" />
        </label>
        <label className="block">
          <span className="text-sm font-bold">Description</span>
          <textarea className="soft-input mt-2 min-h-40 w-full" value={form.description} onPaste={handlePaste} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="Describe what happened, who is affected, and paste screenshots if needed." />
        </label>
        <div className="grid gap-4 sm:grid-cols-3">
          <label className="block">
            <span className="text-sm font-bold">Category</span>
            <select className="soft-input mt-2 w-full" value={form.category_id} onChange={(event) => setForm({ ...form, category_id: Number(event.target.value) })}>
              {categories.map((category) => <option value={category.id} key={category.id}>{category.name}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="text-sm font-bold">Priority</span>
            <select className="soft-input mt-2 w-full" value={form.priority} onChange={(event) => setForm({ ...form, priority: event.target.value })}>
              {['Low', 'Medium', 'High', 'Critical'].map((priority) => <option key={priority}>{priority}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="text-sm font-bold">Branch</span>
            <input className="soft-input mt-2 w-full" value={form.branch} onChange={(event) => setForm({ ...form, branch: event.target.value })} placeholder="Branch / location" />
          </label>
        </div>
        <label className="flex cursor-pointer flex-col items-center justify-center rounded-3xl border border-dashed border-brand-200 bg-gradient-to-br from-brand-50 to-white p-8 text-center transition hover:border-brand-500 hover:shadow-lg hover:shadow-brand-500/10 dark:border-slate-700 dark:from-slate-900 dark:to-slate-950">
          <CloudUpload size={36} className="text-brand-600" />
          <span className="mt-3 text-sm font-bold">Drop screenshots or documents here</span>
          <span className="mt-1 text-xs text-slate-500">jpg, png, pdf, docx, xlsx up to configured limit</span>
          <input type="file" multiple className="hidden" accept=".jpg,.jpeg,.png,.pdf,.docx,.xlsx" onChange={(event) => setFiles(Array.from(event.target.files || []))} />
        </label>
        {files.length ? (
          <div className="grid gap-2 sm:grid-cols-2">
            {files.map((file) => (
              <div className="flex items-center gap-2 rounded-2xl bg-slate-50 px-3 py-2 text-sm dark:bg-slate-800" key={file.name}>
                <Paperclip size={16} className="text-brand-600" />
                <span className="truncate">{file.name}</span>
              </div>
            ))}
          </div>
        ) : null}
        <button className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-brand-600 to-violet-600 px-5 py-3 font-bold text-white shadow-lg shadow-brand-500/25 transition hover:-translate-y-0.5" disabled={createTicket.isPending}>
          {createTicket.isPending ? <Loader2 className="animate-spin" size={18} /> : <FileText size={18} />}
          {createTicket.isPending ? 'Creating...' : 'Submit Ticket'}
        </button>
      </form>
    </div>
  );
}
