export default function StatCard({ label, value, unit, sub, tone, className = '' }) {
  const classes = ['stat', tone && `stat-${tone}`, className].filter(Boolean).join(' ')
  return (
    <div className={classes}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">
        {value}
        {unit && value !== '—' ? <small>{unit}</small> : null}
      </span>
      {sub ? <span className="stat-sub">{sub}</span> : null}
    </div>
  )
}
