import { useQuery } from '@tanstack/react-query';
import { Filter, MoreHorizontal, Plus, Search, SlidersHorizontal } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useSearchParams } from 'react-router-dom';
import { useEffect, useState } from 'react';

import { api } from '../api/client.js';
import { Badge } from '../components/ui/Badge.jsx';

function priorityTone(priority) {
  return { Low: 'green', Medium: 'blue', High: 'amber', Critical: 'red' }[priority] || 'slate';
}

function statusTone(status) {
  return {
    Open: 'blue',
    Assigned: 'purple',
    'In Progress': 'amber',
    'Waiting User': 'amber',
    Resolved: 'green',
    Closed: 'slate'
  }[status] || 'slate';
}

export function TicketsPage() {
  const [searchParams] = useSearchParams();
  const [params, setParams] = useState({ search: searchParams.get('search') || '', status: searchParams.get('status') || '', priority: '', sort_by: 'created_at', sort_order: 'desc' });
  useEffect(() => {
    setParams((current) => ({ ...current, search: searchParams.get('search') || '', status: searchParams.get('status') || '' }));
  }, [searchParams]);
  const { data, isLoading } = useQuery({
    queryKey: ['tickets', params],
    queryFn: async () => (await api.get('/tickets', { params })).data
  });

  return (
    <div className="space-y-5">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-600">Ticket Management</p>
          <h1 className="mt-1 text-3xl font-black tracking-tight">Tickets</h1>
          <p className="mt-1 text-sm text-slate-500">Search, filter, assign, bulk review and track support cases.</p>
        </div>
        <Link className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-brand-600 to-violet-600 px-4 py-2.5 text-sm font-bold text-white shadow-lg shadow-brand-500/25 transition hover:-translate-y-0.5" to="/tickets/new">
          <Plus size={17} /> Create Ticket
        </Link>
      </div>
      <div className="premium-panel flex flex-wrap items-center gap-3 p-3">
        <div className="flex min-w-[260px] flex-1 items-center gap-2 rounded-2xl border border-slate-200 bg-white px-3 py-2.5 dark:border-slate-800 dark:bg-slate-950">
          <Search size={18} className="text-slate-400" />
          <input className="w-full bg-transparent text-sm outline-none" placeholder="Search ticket number or subject" value={params.search} onChange={(e) => setParams({ ...params, search: e.target.value })} />
        </div>
        <select className="soft-input" value={params.status} onChange={(e) => setParams({ ...params, status: e.target.value })}>
          <option value="">All status</option>
          {['Open', 'Assigned', 'In Progress', 'Waiting User', 'Resolved', 'Closed'].map((x) => <option key={x}>{x}</option>)}
        </select>
        <select className="soft-input" value={params.priority} onChange={(e) => setParams({ ...params, priority: e.target.value })}>
          <option value="">All priority</option>
          {['Low', 'Medium', 'High', 'Critical'].map((x) => <option key={x}>{x}</option>)}
        </select>
        <select className="soft-input" value={`${params.sort_by}:${params.sort_order}`} onChange={(e) => { const [sort_by, sort_order] = e.target.value.split(':'); setParams({ ...params, sort_by, sort_order }); }}>
          <option value="created_at:desc">Newest first</option>
          <option value="created_at:asc">Oldest first</option>
          <option value="priority:asc">Priority</option>
          <option value="status:asc">Status</option>
        </select>
      </div>
      <div className="premium-panel overflow-hidden">
        <table className="w-full min-w-[760px] text-left text-sm">
          <thead className="bg-slate-50/80 text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-800">
            <tr>
              <th className="px-4 py-3">Ticket</th>
              <th className="px-4 py-3">Subject</th>
              <th className="px-4 py-3">Priority</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Branch</th>
              <th className="px-4 py-3">Created By</th>
              <th className="px-4 py-3">Assign To</th>
              <th className="px-4 py-3">Created</th>
              <th className="px-4 py-3"></th>
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              <tr><td className="px-4 py-8 text-slate-500" colSpan="9">Loading tickets...</td></tr>
            ) : data?.items?.length ? (
              data.items.map((ticket) => (
                <tr key={ticket.id} className="border-t border-slate-100 transition hover:bg-brand-50/40 dark:border-slate-800 dark:hover:bg-slate-800/50">
                  <td className="px-4 py-4 font-bold text-brand-700"><Link to={`/tickets/${ticket.id}`}>{ticket.ticket_number}</Link></td>
                  <td className="px-4 py-4">
                    <div className="flex items-center gap-2">
                      <Link className="font-semibold text-slate-900 hover:text-brand-700 dark:text-slate-100" to={`/tickets/${ticket.id}`}>{ticket.subject}</Link>
                      {ticket.unread_count > 0 ? <span className="rounded-full bg-brand-600 px-2 py-0.5 text-xs font-bold text-white">{ticket.unread_count}</span> : null}
                    </div>
                    <p className="mt-1 line-clamp-1 text-xs text-slate-500">{ticket.description}</p>
                  </td>
                  <td className="px-4 py-4"><Badge tone={priorityTone(ticket.priority)}>{ticket.priority}</Badge></td>
                  <td className="px-4 py-4"><Badge tone={statusTone(ticket.status)}>{ticket.status}</Badge></td>
                  <td className="px-4 py-3">{ticket.branch || '-'}</td>
                  <td className="px-4 py-3">{ticket.created_by_name || '-'}</td>
                  <td className="px-4 py-3">{ticket.assigned_engineer_name || 'Unassigned'}</td>
                  <td className="px-4 py-3">{new Date(ticket.created_at).toLocaleString()}</td>
                  <td className="px-4 py-3"><button className="rounded-xl p-2 hover:bg-slate-100 dark:hover:bg-slate-800"><MoreHorizontal size={17} /></button></td>
                </tr>
              ))
            ) : (
              <tr><td className="px-4 py-10 text-center text-slate-500" colSpan="9">No tickets found.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between text-sm text-slate-500">
        <span>{data?.total || 0} tickets</span>
        <div className="flex gap-2">
          <button className="rounded-xl border border-slate-200 bg-white px-3 py-2 font-semibold dark:border-slate-800 dark:bg-slate-900">Previous</button>
          <button className="rounded-xl border border-slate-200 bg-white px-3 py-2 font-semibold dark:border-slate-800 dark:bg-slate-900">Next</button>
        </div>
      </div>
    </div>
  );
}
