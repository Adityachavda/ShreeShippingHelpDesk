export function Card({ title, value, description, icon: Icon }) {
  return (
    <div className="premium-panel group p-5 transition duration-300 hover:-translate-y-0.5 hover:shadow-[0_22px_60px_rgba(99,102,241,0.14)]">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <p className="mt-2 text-3xl font-bold tracking-tight">{value}</p>
          {description ? <p className="mt-1 text-xs text-slate-500">{description}</p> : null}
        </div>
        {Icon ? (
          <div className="rounded-2xl bg-gradient-to-br from-brand-500 to-violet-500 p-3 text-white shadow-lg shadow-brand-500/20">
            <Icon size={20} />
          </div>
        ) : null}
      </div>
    </div>
  );
}
