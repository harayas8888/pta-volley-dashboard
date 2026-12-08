import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, XAxis, YAxis } from 'recharts'
import { COLORS, axisStyle } from './theme'

/**
 * 横棒グラフ(ランキング用)
 * data: [{ name, value, label }]  上から順に表示。highlight件数だけオレンジ(上位)。
 */
export default function RankBarChart({ data, highlight = 3, unit = '', nameWidth = 128, labelWidth = 92 }) {
  const height = Math.max(120, data.length * 34 + 16)
  return (
    <div className="chart-box" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: labelWidth, bottom: 4, left: 0 }} barCategoryGap={6}>
          <XAxis type="number" hide domain={[0, 'dataMax']} />
          <YAxis type="category" dataKey="name" width={nameWidth} tick={{ ...axisStyle, fill: COLORS.text, fontSize: 12 }} axisLine={false} tickLine={false} interval={0} />
          <Bar dataKey="value" radius={[0, 6, 6, 0]} isAnimationActive={false}>
            {data.map((d, i) => (
              <Cell key={d.name} fill={i < highlight ? COLORS.orange : COLORS.blue} />
            ))}
            <LabelList dataKey="label" position="right" style={{ fontSize: 11, fill: COLORS.text, fontWeight: 600 }} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      {unit ? <span className="sr-only">{unit}</span> : null}
    </div>
  )
}
