import Card from '../components/Card'
import StatCard from '../components/StatCard'
import CourtHeatmap from '../components/CourtHeatmap'
import TopRanks from '../components/TopRanks'
import MemoBox from '../components/MemoCard'
import SchoolSelect from '../components/SchoolSelect'
import RadarChartCard from '../charts/RadarChartCard'
import RankBarChart from '../charts/RankBarChart'
import { hrefFor } from '../hooks/useHashRoute'
import { COLORS } from '../charts/theme'
import { RESULT_LABEL, fmtAvg, fmtDate, fmtPct } from '../utils/format'

const DEFAULT_SCHOOL = '有松中'

export default function SchoolPage({ meta, schools, matches, param }) {
  const courses = meta.masters.courses
  const school = schools.find((s) => s.id === param) || schools.find((s) => s.id === DEFAULT_SCHOOL) || schools[0]
  if (!school) return <div className="page"><p className="empty-note">学校データがありません。</p></div>

  const r = school.record
  const noMatch = r.matches === 0
  const byId = Object.fromEntries(school.scoreCourses.items.map((i) => [i.id, i]))
  const bars = school.scoreCourses.rankedIds.map((id) => ({ name: byId[id].name, value: byId[id].count, label: `${byId[id].count}件 ${fmtPct(byId[id].ratio)}` }))
  const history = matches.filter((m) => m.school === school.id)
  const opp = school.opponentMistakes
  const noData = (total) => !total

  return (
    <div className="page">
      <div className="page-head">
        <h1 className="page-title">他校分析</h1>
        <SchoolSelect schools={schools} value={school.id} onChange={(id) => { window.location.hash = hrefFor('school', id).slice(1) }} />
      </div>

      <section className="school-hero">
        <h2>{school.name}</h2>
        <div className="stat-grid stat-grid-5">
          <StatCard label="対戦数" value={noMatch ? '—' : r.matches} unit="試合" />
          <StatCard label="勝ち" value={noMatch ? '—' : r.wins} unit="勝" tone="blue" />
          <StatCard label="負け" value={noMatch ? '—' : r.losses} unit="敗" />
          <StatCard label="引き分け" value={noMatch ? '—' : r.draws} unit="分" />
          <StatCard label="勝率" value={fmtPct(r.winRate)} tone="navy" sub={noMatch ? '試合データなし' : '引き分けも試合数に含む'} />
        </div>
      </section>

      {noMatch ? (
        <p className="empty-note">この学校との試合データはまだありません。</p>
      ) : (
        <>
          <div className="grid-2">
            <Card title="得点傾向ヒートマップ" subtitle={`${meta.teamName}が${school.name}に対して得点したコース(コース記録のある得点に占める割合)`}>
              <CourtHeatmap courses={courses} items={school.scoreCourses.items} total={school.scoreCourses.total} tone="blue" label={`${school.name} 得点傾向ヒートマップ`} />
            </Card>
            <Card title="得点コースランキング" subtitle="得点しやすいコースの順位">
              <TopRanks block={school.scoreCourses} />
              {bars.length > 0 && (
                <>
                  <h3 className="mini-title">コース別の件数と構成比</h3>
                  <RankBarChart data={bars} nameWidth={132} />
                </>
              )}
              <MemoBox title="得点傾向メモ" text={school.memos.score} />
            </Card>
          </div>

          <div className="grid-2">
            <Card tag="相手校" title="相手校の凡ミス分析" subtitle={`${school.name}側のミス(総ミス数に対する割合)`}>
              {noData(opp.total) ? (
                <p className="empty-note">凡ミスの記録がありません。</p>
              ) : (
                <>
                  <RadarChartCard data={opp.items} color={COLORS.navy} seriesName="凡ミスの割合" height={300} />
                  <table className="mini-table">
                    <thead><tr><th>種類</th><th>件数</th><th>構成比</th><th><span className="per-set-label">1セット平均</span></th></tr></thead>
                    <tbody>
                      {opp.items.map((it) => (
                        <tr key={it.id}><th scope="row">{it.name}</th><td>{it.count}</td><td>{fmtPct(it.ratio)}</td><td><span className="per-set-value">{fmtAvg(it.perMatch)}</span></td></tr>
                      ))}
                      <tr className="total-row"><th scope="row">合計</th><td>{opp.total}</td><td>100%</td><td><span className="per-set-value">{fmtAvg(opp.perMatchTotal)}</span></td></tr>
                    </tbody>
                  </table>
                </>
              )}
            </Card>

            <Card tag="相手校" title="相手校のアタックコース分析" subtitle="相手アタックのコース(失点コースの割合)">
              {noData(school.lossCourses.total) ? (
                <p className="empty-note">アタックコースの記録がありません。</p>
              ) : (
                <RadarChartCard data={school.lossCourses.items} color={COLORS.orange} seriesName="アタックコースの割合" height={360} />
              )}
            </Card>
          </div>

          <Card tag="自チーム" tagTone="orange" title="自チームの得点コース分析" subtitle={`${meta.teamName}が${school.name}から得点したコースの割合(レーダーが外側に伸びるほど得点しやすい)`}>
            {noData(school.scoreCourses.total) ? (
              <p className="empty-note">得点コースの記録がありません。</p>
            ) : (
              <RadarChartCard data={school.scoreCourses.items} color={COLORS.blue} seriesName="得点コースの割合" height={360} />
            )}
          </Card>

          <Card title="攻略メモ・注意点" subtitle="Excelに記載されたメモをそのまま表示しています">
            <div className="memo-grid">
              <MemoBox title="得点傾向メモ" text={school.memos.score} tone="blue" />
              <MemoBox title="失点傾向メモ" text={school.memos.loss} tone="orange" />
            </div>
            <p className="fine">※失点傾向メモには、相手アタッカーへの注意点が含まれます。</p>
          </Card>

          <Card title="対戦履歴">
            <ul className="history">
              {history.map((m) => (
                <li key={m.id}>
                  <span className="h-date">{fmtDate(m.date)}</span>
                  <span className="h-score">{m.scoreText.split(' ').map((t) => <span key={t} className="set-chip">{t}</span>)}</span>
                  <span className={`h-result ${m.result}`}>{RESULT_LABEL[m.result]}({m.mySets}-{m.oppSets})</span>
                </li>
              ))}
            </ul>
          </Card>
        </>
      )}
    </div>
  )
}
