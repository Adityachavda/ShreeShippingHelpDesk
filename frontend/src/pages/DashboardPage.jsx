import { useQuery } from '@tanstack/react-query';
import { Clock, ListChecks, Plus, ShieldAlert, TicketCheck, Users } from 'lucide-react';
import { Link } from 'react-router-dom';

import { api } from '../api/client.js';
import { Card } from '../components/ui/Card.jsx';
import { hasRole, IT_ROLES } from '../lib/roles.js';
import { useAuthStore } from '../stores/authStore.js';

export function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: async () => (await api.get('/dashboard/summary')).data
  });

  const summary = data || {};
  const canSeeAnalytics = hasRole(user, IT_ROLES) || hasRole(user, ['Management']);
  return (
    <div className="space-y-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-600">Help Desk Command Center</p>
          <h1 className="mt-1 text-3xl font-black tracking-tight">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">Ticket workload, SLA risk, team performance and recent support activity.</p>
        </div>
        <Link className="inline-flex items-center gap-2 rounded-2xl bg-brand-600 px-4 py-2.5 text-sm font-bold text-white shadow-lg shadow-brand-500/25 transition hover:-translate-y-0.5" to="/tickets/new">
          <Plus size={17} /> Quick Create
        </Link>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <Link to="/tickets?status=Open"><Card title="Open Tickets" value={isLoading ? '...' : summary.total_open_tickets ?? 0} icon={TicketCheck} description="Click to view" /></Link>
        <Link to="/tickets?status=Closed"><Card title="Closed" value={isLoading ? '...' : summary.closed_tickets ?? 0} icon={ListChecks} description="Completed" /></Link>
        <Link to="/tickets?status=Assigned"><Card title="Pending" value={isLoading ? '...' : summary.pending_tickets ?? 0} icon={Clock} description="Waiting action" /></Link>
        <Card title="Overdue" value={isLoading ? '...' : summary.overdue_tickets ?? 0} icon={ShieldAlert} description="Needs action" />
        <Card title="Assigned" value={isLoading ? '...' : summary.assigned_tickets ?? 0} icon={Users} description="Your queue" />
      </div>
      {canSeeAnalytics ? <div className="grid gap-5 xl:grid-cols-3">
        <section className="premium-panel p-5">
          <h2 className="font-bold">SLA Health</h2>
          <div className="mt-4 space-y-3 text-sm">
            <div className="flex items-center justify-between rounded-2xl bg-blue-50 p-3 dark:bg-blue-950/30"><span>Within SLA</span><span className="font-bold text-blue-700 dark:text-blue-300">{summary.sla_pending ?? 0}</span></div>
            <div className="flex items-center justify-between rounded-2xl bg-rose-50 p-3 dark:bg-rose-950/30"><span>Overdue</span><span className="font-bold text-rose-700 dark:text-rose-300">{summary.overdue_tickets ?? 0}</span></div>
          </div>
        </section>
        <section className="premium-panel p-5">
          <h2 className="font-bold">Work Queue</h2>
          <div className="mt-4 space-y-3 text-sm">
            <Link className="flex items-center justify-between rounded-2xl bg-slate-50 p-3 dark:bg-slate-800/70" to="/tickets?status=Assigned"><span>Assigned</span><span className="font-bold text-brand-700">{summary.assigned_tickets ?? 0}</span></Link>
            <Link className="flex items-center justify-between rounded-2xl bg-slate-50 p-3 dark:bg-slate-800/70" to="/tickets?status=In%20Progress"><span>In progress or waiting</span><span className="font-bold text-brand-700">{summary.pending_tickets ?? 0}</span></Link>
          </div>
        </section>
        <section className="premium-panel p-5">
          <h2 className="font-bold">Access Scope</h2>
          <p className="mt-3 text-sm text-slate-500">Dashboard totals are calculated from tickets you are allowed to see.</p>
          <p className="mt-4 rounded-2xl bg-brand-50 p-3 text-sm font-bold text-brand-700 dark:bg-slate-800 dark:text-blue-200">{user?.role || 'Employee'}</p>
        </section>
      </div> : null}
    </div>
  );
}
