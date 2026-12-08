import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts'
import { COLORS } from './theme'
import { wrapLabel } from '../utils/labels'

// 項目名を複数行にして、スマートフォンでも見切れないようにするラベル
function WrapTick({ x, y, cx, cy, payload }) {
  const lines = wrapLabel(payload.value)
  const lh = 12
  const nx = x + (x - cx) * 0.07
  const ny = y + (y - cy) * 0.07
  const anchor = nx < cx - 8 ? 'end' : nx > cx + 8 ? 'start' : 'middle'
  const startDy = ny < cy - 8 ? -(lines.length - 1) * lh : ny > cy + 8 ? 6 : -(lines.length - 1) * lh * 0.5
  return (
    <text x={nx} y={ny} textAnchor={anchor} fill={COLORS.text} fontSize={11} fontWeight={600}>
      {lines.map((l, i) => (
        <tspan key={i} x={nx} dy={i === 0 ? startDy : lh}>
          {l}
        </tspan>
      ))}
    </text>
  )
}

/**
 * data: [{ name, ratio(0〜1 / null), count? }]
 * 構成比(%)をレーダーで表示する。nullは「データなし」なので0扱いにせず、全体がnullなら呼び出し側で空表示にする。
 */
export default function RadarChartCard({ data, color = COLORS.blue, height = 330, seriesName = '構成比' }) {
  const rows = data.map((d) => ({ name: d.name, value: d.ratio == null ? 0 : +(d.ratio * 100).toFixed(2), count: d.count }))
  const max = Math.max(...rows.map((r) => r.value), 5)
  const top = Math.ceil(max / 5) * 5
  return (
    <div className="chart-box" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={rows} cx="50%" cy="50%" outerRadius="66%" margin={{ top: 16, right: 28, bottom: 16, left: 28 }}>
          <PolarGrid stroke={COLORS.grid} />
          <PolarAngleAxis dataKey="name" tick={<WrapTick />} />
          <PolarRadiusAxis angle={90} domain={[0, top]} tickCount={4} tick={{ fontSize: 9, fill: COLORS.muted }} tickFormatter={(v) => `${v}%`} axisLine={false} />
          <Radar name={seriesName} dataKey="value" stroke={color} fill={color} fillOpacity={0.28} strokeWidth={2} dot={{ r: 3, fill: color }} isAnimationActive={false} />
          <Tooltip
            formatter={(v, _n, p) => [`${v.toFixed(1)}%${p.payload.count != null ? `(${p.payload.count}件)` : ''}`, seriesName]}
            contentStyle={{ borderRadius: 10, border: `1px solid ${COLORS.grid}`, fontSize: 12 }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
