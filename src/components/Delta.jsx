import { fmtSigned } from '../utils/format'

// 前試合比の表示。ミスは「増えた=オレンジ(要注意)」「減った=ブルー(改善)」(Excelの赤/青と同じ意味)
export default function Delta({ value }) {
  if (value == null) return <span className="delta none">—</span>
  const cls = value > 0 ? 'up' : value < 0 ? 'down' : 'flat'
  const mark = value > 0 ? '▲' : value < 0 ? '▼' : '−'
  return (
    <span className={`delta ${cls}`}>
      {mark} {fmtSigned(value)}
    </span>
  )
}
