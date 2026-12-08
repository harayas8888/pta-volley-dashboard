import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { COLORS, SERIES_COLORS, axisStyle } from './theme'
import { fmtDate } from '../utils/format'

/**
 * 試合ごとのミス推移(折れ線)
 * matches: team.matches / mistakes: master.mistakes / visible: 表示するid配列 / cumulative: 累計表示
 * 試合が増えるとJSONの行が増えるだけでグラフに反映される。
 */
export default function TrendLineChart({ matches, mistakes, visible, cumulative = false }) {
  const running = {}
  const rows = matches.map((m, i) => {
    const row = { n: i + 1, label: `第${i + 1}戦`, date: m.date, school: m.school }
    mistakes.forEach((k) => {
      const v = m.mistakes[k.id]
      running[k.id] = (running[k.id] || 0) + v
      row[k.id] = cumulative ? running[k.id] : v
    })
    return row
  })
  return (
    <div className="chart-box" style={{ height: 320 }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ top: 12, right: 12, bottom: 4, left: -12 }}>
          <CartesianGrid stroke={COLORS.grid} strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="n" tick={axisStyle} tickLine={false} axisLine={{ stroke: COLORS.grid }} tickFormatter={(n) => `第${n}戦`} interval="preserveStartEnd" minTickGap={18} />
          <YAxis allowDecimals={false} tick={axisStyle} tickLine={false} axisLine={false} width={40} domain={[0, 'auto']} />
          <Tooltip
            labelFormatter={(n) => {
              const r = rows[n - 1]
              return r ? `第${n}戦 ${fmtDate(r.date)} ${r.school}` : ''
            }}
            contentStyle={{ borderRadius: 10, border: `1px solid ${COLORS.grid}`, fontSize: 12 }}
          />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {mistakes.map((k, i) =>
            visible.includes(k.id) ? (
              <Line key={k.id} type="monotone" dataKey={k.id} name={k.name} stroke={SERIES_COLORS[i % SERIES_COLORS.length]} strokeWidth={2.2} dot={{ r: 3 }} activeDot={{ r: 5 }} isAnimationActive={false} />
            ) : null,
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
