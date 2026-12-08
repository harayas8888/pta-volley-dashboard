import Card from '../components/Card'
import StatCard from '../components/StatCard'
import CourtHeatmap from '../components/CourtHeatmap'
import TopRanks from '../components/TopRanks'
import MemoBox from '../components/MemoCard'
import RankBarChart from '../charts/RankBarChart'
import { hrefFor } from '../hooks/useHashRoute'
import { fmtPct, fmtSigned } from '../utils/format'

function courseBars(block) {
  const byId = Object.fromEntries(block.items.map((i) => [i.id, i]))
  return block.rankedIds.map((id) => ({ name: byId[id].name, value: byId[id].count, label: `${byId[id].count}件 ${fmtPct(byId[id].ratio)}` }))
}

export default function OverallPage({ meta, overall }) {
  const r = overall.record
  const courses = meta.masters.courses
  return (
    <div className="page">
      <h1 className="page-title">全体分析</h1>

      <div className="stat-grid">
        <StatCard label="通算試合数" value={r.matches} unit="試合" />
        <StatCard label="勝ち" value={r.wins} unit="勝" tone="blue" />
        <StatCard label="負け" value={r.losses} unit="敗" />
        <StatCard label="引き分け" value={r.draws} unit="分" />
        <StatCard label="勝率" value={fmtPct(r.winRate)} sub="引き分けも試合数に含む" tone="navy" />
        <StatCard label="得失点差" value={fmtSigned(r.pointDiff)} sub={`${r.pointsFor}得点 / ${r.pointsAgainst}失点`} tone="orange" />
      </div>

      <Card title="学校別対戦成績" subtitle="学校名をタップすると、その学校の他校分析へ移動します">
        <div className="school-table" role="table">
          <div className="st-head" role="row">
            <span>学校</span><span>試合</span><span>勝</span><span>負</span><span>分</span><span className="st-bar-col">勝率</span>
          </div>
          {overall.schoolRecords.map((s) => (
            <a key={s.id} href={hrefFor('school', s.id)} className="st-row" role="row">
              <span className="st-name">{s.name}<i aria-hidden="true">›</i></span>
              <span>{s.matches}</span>
              <span>{s.wins}</span>
              <span>{s.losses}</span>
              <span>{s.draws}</span>
              <span className="st-bar-col">
                <span className="bar-track"><span className="bar-fill" style={{ width: `${(s.winRate ?? 0) * 100}%` }} /></span>
                <b>{fmtPct(s.winRate, 0)}</b>
              </span>
            </a>
          ))}
        </div>
      </Card>

      <div className="grid-2">
        <Card title="全校累計の得点傾向ヒートマップ" subtitle="どのコースで得点しているか(コース記録のある得点に占める割合)">
          <CourtHeatmap courses={courses} items={overall.scoreCourses.items} total={overall.scoreCourses.total} tone="blue" label="全校累計 得点傾向ヒートマップ" />
        </Card>
        <Card title="得点コースランキング" subtitle="全校累計">
          <TopRanks block={overall.scoreCourses} />
          <h3 className="mini-title">コース別の件数</h3>
          <RankBarChart data={courseBars(overall.scoreCourses)} nameWidth={132} />
        </Card>
      </div>

      <Card title="全校累計の傾向メモ">
        <MemoBox title="得点傾向メモ" text={overall.memos.score} emptyText="全校累計の得点傾向メモは未登録です。" />
      </Card>
    </div>
  )
}
