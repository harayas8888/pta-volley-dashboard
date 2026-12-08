import { fmtPct } from '../utils/format'

// コース1〜3位のカード(Excelの「最多コース1〜3位」と同じ順位決定。同数は一覧の上にある方が上位)
export default function TopRanks({ block }) {
  const byId = Object.fromEntries(block.items.map((i) => [i.id, i]))
  if (!block.top3.length) return <p className="empty-note">コースが記録された得点がまだありません。</p>
  return (
    <ol className="top-ranks">
      {block.top3.map((id, i) => (
        <li key={id} className={`top-rank rank-${i + 1}`}>
          <span className="rank-badge">{i + 1}位</span>
          <span className="rank-name">{byId[id].name}</span>
          <span className="rank-ratio">{fmtPct(byId[id].ratio)}</span>
          <span className="rank-count">{byId[id].count}件</span>
        </li>
      ))}
    </ol>
  )
}
