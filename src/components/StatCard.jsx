export default function StatCard({ label, value, unit, sub, tone }) {
  return (
    <div className={`stat ${tone ? `stat-${tone}` : ''}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">
        {value}
        {unit && value !== '—' ? <small>{unit}</small> : null}
      </span>
      {sub ? <span className="stat-sub">{sub}</span> : null}
    </div>
  )
}
