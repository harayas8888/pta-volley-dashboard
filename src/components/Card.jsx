export default function Card({ title, subtitle, tag, tagTone = 'navy', children, className = '' }) {
  return (
    <section className={`card ${className}`}>
      {(title || tag) && (
        <header className="card-head">
          <div>
            {tag && <span className={`tag tag-${tagTone}`}>{tag}</span>}
            {title && <h2 className="card-title">{title}</h2>}
            {subtitle && <p className="card-sub">{subtitle}</p>}
          </div>
        </header>
      )}
      {children}
    </section>
  )
}
