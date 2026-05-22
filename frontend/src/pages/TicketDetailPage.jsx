import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Clock3, MessageSquareText, Paperclip, Send, ShieldCheck, TimerReset } from 'lucide-react';
import { useState } from 'react';
import { useParams } from 'react-router-dom';

import { api } from '../api/client.js';
import { AttachmentPreview } from '../components/ui/AttachmentPreview.jsx';
import { ADMIN_ROLES, IT_ROLES, hasRole } from '../lib/roles.js';
import { useAuthStore } from '../stores/authStore.js';

function formatDuration(minutes) {
  if (minutes === null || minutes === undefined) return '-';
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  if (hours < 24) return mins ? `${hours} hr ${mins} min` : `${hours} hr`;
  const days = Math.floor(hours / 24);
  const remainingHours = hours % 24;
  if (days < 30) return remainingHours ? `${days} day ${remainingHours} hr` : `${days} day`;
  const months = Math.floor(days / 30);
  const remainingDays = days % 30;
  return remainingDays ? `${months} month ${remainingDays} day` : `${months} month`;
}

export function TicketDetailPage() {
  const { ticketId } = useParams();
  const queryClient = useQueryClient();
  const user = useAuthStore((state) => state.user);
  const [body, setBody] = useState('');
  const [replyFiles, setReplyFiles] = useState([]);
  const [assignee, setAssignee] = useState('');
  const { data: ticket, isLoading } = useQuery({
    queryKey: ['ticket', ticketId],
    queryFn: async () => (await api.get(`/tickets/${ticketId}`)).data
  });
  const reply = useMutation({
    mutationFn: async () => {
      const message = (await api.post(`/tickets/${ticketId}/messages`, { body: body || 'Attachment', message_type: 'Reply' })).data;
      for (const file of replyFiles) {
        const data = new FormData();
        data.append('file', file);
        await api.post(`/tickets/${ticketId}/attachments?message_id=${message.id}`, data, { headers: { 'Content-Type': 'multipart/form-data' } });
      }
      return message;
    },
    onSuccess: () => {
      setBody('');
      setReplyFiles([]);
      queryClient.invalidateQueries({ queryKey: ['ticket', ticketId] });
    }
  });
  const users = useQuery({
    queryKey: ['admin-users'],
    queryFn: async () => (await api.get('/admin/users')).data,
    enabled: hasRole(user, ADMIN_ROLES)
  });
  const assign = useMutation({
    mutationFn: async () => (await api.post(`/tickets/${ticketId}/assign`, { assigned_engineer_id: Number(assignee) })).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ticket', ticketId] })
  });
  const changeStatus = useMutation({
    mutationFn: async (status) => (await api.post(`/tickets/${ticketId}/status`, { status })).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ticket', ticketId] })
  });

  function handlePaste(event) {
    const pastedFiles = Array.from(event.clipboardData?.files || []).filter((file) => file.type.startsWith('image/'));
    if (pastedFiles.length) {
      setReplyFiles((current) => [...current, ...pastedFiles]);
    }
  }

  if (isLoading) return <p className="text-slate-500">Loading ticket...</p>;
  const isClosed = ticket.status === 'Closed';

  return (
    <div className="grid gap-5 xl:grid-cols-[1fr_380px]">
      <section className="min-w-0">
        <div className="mb-5">
          <p className="text-sm font-bold text-brand-700">{ticket.ticket_number}</p>
          <h1 className="mt-1 text-3xl font-black tracking-tight">{ticket.subject}</h1>
          <p className="mt-2 text-sm text-slate-500">{ticket.description}</p>
        </div>
        <div className="premium-panel overflow-hidden">
          <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-4 font-bold dark:border-slate-800"><MessageSquareText size={18} className="text-brand-600" /> Conversation</div>
          <div className="max-h-[56vh] space-y-3 overflow-y-auto p-4">
            {ticket.messages?.map((message) => {
              const mine = message.author_id === user?.id;
              return (
              <div key={message.id} className={`max-w-[78%] rounded-2xl p-4 text-sm shadow-sm ${mine ? 'ml-auto bg-brand-600 text-white dark:bg-blue-600 dark:text-white' : 'bg-slate-100 text-slate-900 dark:bg-slate-800 dark:text-slate-100'}`}>
                <div className={`mb-1 text-xs font-bold ${mine ? 'text-blue-100' : 'text-brand-700 dark:text-blue-300'}`}>{message.author_name} - {message.author_role}</div>
                <p>{message.body}</p>
                {message.attachments?.map((file) => <AttachmentPreview file={file} compact key={file.id} />)}
                <p className={`mt-2 text-xs ${mine ? 'text-blue-100' : 'text-slate-500'}`}>{new Date(message.created_at).toLocaleString()}</p>
              </div>
            )})}
          </div>
          {!isClosed ? <form
            className="flex items-end gap-2 border-t border-slate-100 bg-white p-3 dark:border-slate-800 dark:bg-slate-900"
            onSubmit={(event) => {
              event.preventDefault();
              reply.mutate();
            }}
          >
            <label className="cursor-pointer rounded-2xl p-3 hover:bg-slate-100 dark:hover:bg-slate-800" title="Attach file">
              <Paperclip size={18} />
              <input type="file" multiple className="hidden" accept=".jpg,.jpeg,.png,.pdf,.docx,.xlsx" onChange={(e) => setReplyFiles(Array.from(e.target.files || []))} />
            </label>
            <div className="min-w-0 flex-1">
              <textarea className="soft-input min-h-12 w-full" value={body} onPaste={handlePaste} onChange={(event) => setBody(event.target.value)} placeholder="Reply, attach, or paste an image..." />
              {replyFiles.length ? (
                <div className="mt-2 flex flex-wrap gap-2">
                  {replyFiles.map((file, index) => (
                    <span className="rounded-lg bg-brand-50 px-2 py-1 text-xs font-bold text-brand-700 dark:bg-slate-800 dark:text-blue-200" key={`${file.name}-${index}`}>
                      {file.name || `Pasted image ${index + 1}`}
                    </span>
                  ))}
                </div>
              ) : null}
            </div>
            <button className="rounded-2xl bg-gradient-to-r from-brand-600 to-violet-600 p-3 text-white shadow-lg shadow-brand-500/20" title="Send reply"><Send size={18} /></button>
          </form> : <div className="border-t border-slate-100 p-4 text-sm font-semibold text-slate-500 dark:border-slate-800 dark:text-slate-300">Ticket is closed. Conversation and assignment are locked.</div>}
        </div>
        {ticket.attachments?.length ? (
          <div className="premium-panel mt-4 p-5">
            <h2 className="font-bold">Ticket Attachments</h2>
            <div className="mt-3 flex flex-wrap gap-2">
              {ticket.attachments.map((file) => (
                <AttachmentPreview file={file} key={file.id} />
              ))}
            </div>
          </div>
        ) : null}
      </section>
      <aside className="space-y-4 text-sm">
        <section className="premium-panel p-5">
          <h2 className="flex items-center gap-2 font-bold"><ShieldCheck size={18} className="text-brand-600" /> Ticket Details</h2>
        {[
          ['Status', ticket.status],
          ['Priority', ticket.priority],
          ['Branch', ticket.branch || '-'],
          ['Assigned Engineer', ticket.assigned_engineer_name || 'Unassigned'],
          ['Due At', ticket.due_at ? new Date(ticket.due_at).toLocaleString() : '-']
        ].map(([label, value]) => (
          <div key={label} className="mt-4 flex justify-between gap-3 border-b border-slate-100 pb-2 dark:border-slate-800">
            <span className="text-slate-500">{label}</span>
            <span className="font-bold">{value}</span>
          </div>
        ))}
        </section>
        {hasRole(user, ADMIN_ROLES) && !isClosed ? (
          <section className="premium-panel p-5">
            <h2 className="font-bold">Assign Ticket</h2>
            <div className="mt-3 flex gap-2">
              <select className="soft-input min-w-0 flex-1" value={assignee} onChange={(event) => setAssignee(event.target.value)}>
                <option value="">Select IT person</option>
                {(users.data || []).filter((row) => IT_ROLES.includes(row.role)).map((row) => (
                  <option value={row.id} key={row.id}>{row.full_name || row.username} - {row.role}</option>
                ))}
              </select>
              <button className="rounded-2xl bg-slate-950 px-4 font-bold text-white dark:bg-white dark:text-slate-950" onClick={() => assign.mutate()} disabled={!assignee}>Assign</button>
            </div>
          </section>
        ) : null}
        {hasRole(user, IT_ROLES) && !isClosed ? (
          <section className="premium-panel p-5">
            <h2 className="font-bold">Workflow</h2>
            <div className="mt-3 flex flex-wrap gap-2">
              {['In Progress', 'Waiting User', 'Resolved'].map((status) => (
                <button className="rounded-full bg-brand-50 px-3 py-2 text-xs font-bold text-brand-700 transition hover:bg-brand-100" onClick={() => changeStatus.mutate(status)} key={status}>{status}</button>
              ))}
              {hasRole(user, ADMIN_ROLES) ? (
                <button className="rounded-full bg-rose-50 px-3 py-2 text-xs font-bold text-rose-700 transition hover:bg-rose-100" onClick={() => changeStatus.mutate('Closed')}>Close</button>
              ) : null}
            </div>
          </section>
        ) : null}
        <section className="premium-panel p-5">
          <h2 className="font-bold">Timing</h2>
          <div className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between"><span className="text-slate-500">First response</span><span className="font-bold">{formatDuration(ticket.first_response_minutes)}</span></div>
            <div className="flex justify-between"><span className="text-slate-500">Resolution</span><span className="font-bold">{formatDuration(ticket.resolution_minutes)}</span></div>
          </div>
        </section>
        <section className="premium-panel p-5">
          <h2 className="flex items-center gap-2 font-bold"><TimerReset size={18} className="text-brand-600" /> SLA Timer</h2>
          <div className="mt-4 flex items-center justify-between rounded-2xl bg-gradient-to-br from-brand-50 to-violet-50 p-4 dark:from-slate-800 dark:to-slate-900">
            <div>
              <p className="text-xs text-slate-500">Due target</p>
              <p className="font-black">{ticket.due_at ? new Date(ticket.due_at).toLocaleString() : '-'}</p>
            </div>
            <Clock3 className="text-brand-600" />
          </div>
        </section>
      </aside>
    </div>
  );
}
