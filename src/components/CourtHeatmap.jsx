import { heatColor } from '../utils/colors'
import { fmtPct } from '../utils/format'

/**
 * バレーボールコート型ヒートマップ。
 * 配置(行・列・結合幅)は meta.masters.courses の row/col/span (= Excelの全校累計シートのヒートマップ配置) をそのまま使う。
 * ネットはコートの下側(Excelと同じ)。
 *  courses: meta.masters.courses / items: [{ id, name, count, ratio }]
 */
export default function CourtHeatmap({ courses, items, total, tone = 'blue', label }) {
  const byId = Object.fromEntries(items.map((i) => [i.id, i]))
  const max = Math.max(0, ...items.map((i) => i.ratio ?? 0))
  const empty = !total
  return (
    <figure className="court-wrap" aria-label={label}>
      <div className={`court ${empty ? 'court-empty' : ''}`}>
        <div className="court-grid">
          {courses.map((c) => {
            const it = byId[c.id]
            const col = heatColor(it?.ratio, max, tone)
            return (
              <div
                key={c.id}
                className="court-cell"
                style={{ gridColumn: `${c.col + 1} / span ${c.span}`, gridRow: c.row + 1, background: col.background, color: col.color }}
                data-course={c.name}
              >
                <span className="court-name">{c.name.replace(/(コーナー|アタッカー)/g, "\u200b$1")}</span>
                <strong className="court-ratio">{fmtPct(it?.ratio)}</strong>
                <span className="court-count">{it ? `${it.count}件` : '—'}</span>
              </div>
            )
          })}
        </div>
        <div className="court-net" aria-label="ネット">
          <span>ネット</span>
        </div>
        {empty && <div className="court-overlay">データなし</div>}
      </div>
      <figcaption className="court-legend">
        <span>少ない</span>
        <i style={{ background: heatColor(0.02, 1, tone).background }} />
        <i style={{ background: heatColor(0.5, 1, tone).background }} />
        <i style={{ background: heatColor(1, 1, tone).background }} />
        <span>多い</span>
        <em>母数 {total ?? '—'}件(コースが記録された{tone === 'orange' ? '失点' : '得点'})</em>
      </figcaption>
    </figure>
  )
}
