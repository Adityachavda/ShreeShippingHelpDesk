import { Bell, Building2, ChevronLeft, Command, LayoutDashboard, LifeBuoy, Menu, Moon, Plus, Search, Settings, Sun, UserCircle2 } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';

import { hasRole, ADMIN_ROLES } from '../../lib/roles.js';
import { useAuthStore } from '../../stores/authStore.js';
import { api } from '../../api/client.js';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/tickets', label: 'Tickets', icon: LifeBuoy },
  { to: '/tickets/new', label: 'New Ticket', icon: Plus },
  { to: '/admin', label: 'Admin', icon: Settings }
];

export function AppLayout() {
  const [dark, setDark] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [showNotifications, setShowNotifications] = useState(false);
  const [globalSearch, setGlobalSearch] = useState('');
  const previousUnread = useRef(0);
  const notifications = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get('/notifications')).data,
    refetchInterval: 30000
  });
  const unreadNotifications = (notifications.data || []).filter((item) => !item.read_at).length;
  const clearNotifications = useMutation({
    mutationFn: async () => api.post('/notifications/clear'),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] })
  });

  useEffect(() => {
    if (previousUnread.current && unreadNotifications > previousUnread.current) {
      try {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        const context = new AudioContext();
        const oscillator = context.createOscillator();
        const gain = context.createGain();
        oscillator.type = 'sine';
        oscillator.frequency.value = 880;
        gain.gain.value = 0.05;
        oscillator.connect(gain);
        gain.connect(context.destination);
        oscillator.start();
        oscillator.stop(context.currentTime + 0.18);
      } catch {
        // Browsers may block sound until the user has interacted with the page.
      }
    }
    previousUnread.current = unreadNotifications;
  }, [unreadNotifications]);

  function toggleTheme() {
    document.documentElement.classList.toggle('dark');
    setDark((value) => !value);
  }

  const filteredNav = navItems.filter((item) => item.to !== '/admin' || hasRole(user, ADMIN_ROLES));

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 lg:flex">
      <aside className={`sticky top-0 z-30 hidden h-screen border-r border-slate-200 bg-white transition-all duration-300 dark:border-slate-800 dark:bg-slate-950 lg:block ${collapsed ? 'w-24' : 'w-72'}`}>
        <div className="flex h-20 items-center gap-3 border-b border-slate-100 px-6 dark:border-slate-800">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-600 font-bold text-white">HD</div>
          {!collapsed ? (
            <div className="min-w-0">
              <p className="truncate text-sm font-bold">Enterprise Help Desk</p>
              <p className="truncate text-xs text-slate-500">Support portal</p>
            </div>
          ) : null}
          <button className="ml-auto rounded-xl p-2 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800" onClick={() => setCollapsed((v) => !v)} title="Collapse sidebar">
            <ChevronLeft size={18} className={collapsed ? 'rotate-180 transition' : 'transition'} />
          </button>
        </div>
        <div className="px-4 py-4">
          <nav className="space-y-1">
            {filteredNav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                title={item.label}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-2xl px-3 py-3 text-sm font-semibold transition ${
                    isActive
                      ? 'bg-brand-50 text-brand-700 dark:bg-slate-900 dark:text-white'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-brand-700 dark:text-slate-300 dark:hover:bg-slate-900 dark:hover:text-white'
                  } ${collapsed ? 'justify-center' : ''}`
                }
              >
                <item.icon size={19} />
                {!collapsed ? item.label : null}
              </NavLink>
            ))}
          </nav>
        </div>
      </aside>
      <main className="min-w-0 flex-1">
        <header className="sticky top-0 z-20 flex min-h-16 items-center justify-between border-b border-slate-200 bg-white px-4 dark:border-slate-800 dark:bg-slate-950 sm:px-6">
          <div className="flex min-w-0 flex-1 items-center gap-3">
            <button className="rounded-xl p-2 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden" title="Menu">
              <Menu size={20} />
            </button>
            <form
              className="hidden w-full max-w-xl items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-2.5 shadow-sm dark:border-slate-800 dark:bg-slate-900 md:flex"
              onSubmit={(event) => {
                event.preventDefault();
                if (globalSearch.trim()) navigate(`/tickets?search=${encodeURIComponent(globalSearch.trim())}`);
              }}
            >
              <Search size={17} className="text-slate-400" />
              <input className="w-full bg-transparent text-sm outline-none" placeholder="Search ticket number or subject..." value={globalSearch} onChange={(event) => setGlobalSearch(event.target.value)} />
              <span className="flex items-center gap-1 rounded-lg bg-slate-100 px-2 py-1 text-xs text-slate-500 dark:bg-slate-800"><Command size={12} /> K</span>
            </form>
          </div>
          <div className="flex items-center gap-2">
            <button className="hidden items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-slate-600 shadow-sm hover:text-brand-700 dark:border-slate-800 dark:bg-slate-900 sm:flex" title="Branch selector">
              <Building2 size={17} /> HO
            </button>
            <div className="relative">
            <button className="relative rounded-xl p-2.5 hover:bg-slate-100 dark:hover:bg-slate-800" title="Notifications" onClick={() => setShowNotifications((value) => !value)}>
              <Bell size={19} />
              {unreadNotifications ? <span className="absolute right-1 top-1 h-2.5 w-2.5 rounded-full bg-rose-500" /> : null}
            </button>
            {showNotifications ? (
              <div className="absolute right-0 top-12 z-50 w-80 rounded-xl border border-slate-200 bg-white p-3 shadow-xl dark:border-slate-800 dark:bg-slate-900">
                <div className="mb-2 flex items-center justify-between gap-3">
                  <p className="text-sm font-bold">Notifications</p>
                  {(notifications.data || []).length ? (
                    <button className="rounded-lg bg-slate-100 px-2 py-1 text-xs font-bold text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200" onClick={() => clearNotifications.mutate()}>
                      Clear
                    </button>
                  ) : null}
                </div>
                <div className="max-h-80 space-y-2 overflow-y-auto">
                  {(notifications.data || []).length ? notifications.data.map((item) => (
                    <button key={item.id} className="block w-full rounded-lg bg-slate-50 p-3 text-left text-sm hover:bg-brand-50 dark:bg-slate-800" onClick={() => item.entity_type === 'ticket' && navigate(`/tickets/${item.entity_id}`)}>
                      <span className="font-semibold">{item.title}</span>
                      <span className="mt-1 block text-xs text-slate-500">{item.message}</span>
                    </button>
                  )) : <p className="p-3 text-sm text-slate-500">No notifications.</p>}
                </div>
              </div>
            ) : null}
            </div>
            <button className="rounded-xl p-2.5 hover:bg-slate-100 dark:hover:bg-slate-800" onClick={toggleTheme} title="Theme">
              {dark ? <Sun size={19} /> : <Moon size={19} />}
            </button>
            <div className="hidden items-center gap-3 rounded-2xl border border-slate-200 bg-white px-3 py-2 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:flex">
              <UserCircle2 size={22} className="text-brand-600" />
              <div className="leading-tight">
                <p className="text-sm font-bold">{user?.display_name || user?.username || 'Help Desk User'}</p>
                <p className="text-xs text-slate-500">{user?.role || 'Employee'}</p>
              </div>
            </div>
            <button
              className="rounded-xl bg-slate-950 px-4 py-2.5 text-sm font-bold text-white shadow-lg shadow-slate-900/10 transition hover:-translate-y-0.5 dark:bg-white dark:text-slate-950"
              onClick={() => {
                logout();
                navigate('/login');
              }}
            >
              Logout
            </button>
          </div>
        </header>
        <section className="p-4 sm:p-6 xl:p-8">
          <Outlet />
        </section>
      </main>
    </div>
  );
}
