import { useState } from 'react'
import Card from '../components/Card'
import StatCard from '../components/StatCard'
import Delta from '../components/Delta'
import RankBarChart from '../charts/RankBarChart'
import TrendLineChart from '../charts/TrendLineChart'
import { SERIES_COLORS } from '../charts/theme'
import { fmtAvg, fmtDate, fmtSigned } from '../utils/format'

export default function TeamPage({ meta, team }) {
  const master = meta.masters.mistakes
  const [visible, setVisible] = useState(master.map((m) => m.id))
  const [cumulative, setCumulative] = useState(false)

  const by = Object.fromEntries(team.mistakes.map((m) => [m.id, m]))
  const n = team.matches.length
  const ranked = team.rankedIds.map((id) => by[id])
  const diff = team.totals.pointsFor - team.totals.pointsAgainst

  if (n === 0) return <div className="page"><h1 className="page-title">自チーム分析</h1><p className="empty-note">試合データがまだありません。</p></div>

  const toggle = (id) => setVisible((v) => (v.includes(id) ? v.filter((x) => x !== id) : [...v, id]))
  const recent = team.matches.filter((m) => team.recentMatchIds.includes(m.id))
  const maxCell = Math.max(1, ...recent.flatMap((m) => master.map((k) => m.mistakes[k.id])))
  const up = master.filter((k) => by[k.id].diffFromPrev > 0)
  const down = master.filter((k) => by[k.id].diffFromPrev < 0)
  const same = master.filter((k) => by[k.id].diffFromPrev === 0)
  const last = team.matches[n - 1]
  const prev = team.matches[n - 2]

  return (
    <div className="page">
      <h1 className="page-title">自チーム分析</h1>

      <div className="stat-grid stat-grid-5">
        <StatCard label="通算試合数" value={n} unit="試合" />
        <StatCard label="通算得点" value={team.totals.pointsFor} unit="点" tone="blue" />
        <StatCard label="通算失点" value={team.totals.pointsAgainst} unit="点" />
        <StatCard label="得失点差" value={fmtSigned(diff)} tone="orange" />
        <StatCard label="総ミス数（1セット平均）" value={fmtAvg(team.totals.mistakesPerSet)} unit="回" sub={`累計 ${team.totals.mistakes}回`} tone="navy" className="stat-average" />
      </div>

      <Card tag="自チーム" tagTone="orange" title="ミス分析" subtitle="東陵中自身のミス(相手チームのミスではありません)">
        <div className="mistake-grid">
          {master.map((k) => {
            const m = by[k.id]
            return (
              <article key={k.id} className="mistake-card">
                <header>
                  <h3>{m.name}</h3>
                  <span className={`rank-pill r${m.rank}`}>{m.rank}位</span>
                </header>
                <p className="mistake-total">{m.total}<small>件(累計)</small></p>
                <dl>
                  <div className="per-set-average"><dt className="per-set-label">1セット平均</dt><dd className="per-set-value">{fmtAvg(m.perSet)}</dd></div>
                  <div><dt>直近3試合の1セット平均</dt><dd>{fmtAvg(m.recent3Avg)}</dd></div>
                  <div><dt>前試合比増減（1セット平均）</dt><dd><Delta value={m.diffFromPrev} /></dd></div>
                </dl>
              </article>
            )
          })}
        </div>
      </Card>

      <Card tag="自チーム" tagTone="orange" title="ミスランキング" subtitle="件数の多い順(同数は一覧の上にある項目が上位)">
        <RankBarChart data={ranked.map((m) => ({ name: m.name, value: m.total, label: `${m.total}件` }))} highlight={1} nameWidth={96} labelWidth={48} />
      </Card>

      <Card tag="自チーム" tagTone="orange" title="ミスの推移" subtitle="試合ごとのミス件数(横軸は試合順。タップで日付・相手校を表示)">
        <div className="toolbar">
          <div className="seg" role="group" aria-label="表示切替">
            <button className={!cumulative ? 'on' : ''} onClick={() => setCumulative(false)}>試合ごと</button>
            <button className={cumulative ? 'on' : ''} onClick={() => setCumulative(true)}>累計</button>
          </div>
        </div>
        <div className="chips">
          {master.map((k, i) => (
            <button key={k.id} className={`chip ${visible.includes(k.id) ? 'on' : ''}`} style={{ '--c': SERIES_COLORS[i % SERIES_COLORS.length] }} onClick={() => toggle(k.id)} aria-pressed={visible.includes(k.id)}>
              <i /> {k.name}
            </button>
          ))}
        </div>
        <TrendLineChart matches={team.matches} mistakes={master} visible={visible} cumulative={cumulative} />
      </Card>

      <Card tag="自チーム" tagTone="orange" title="直近の状況" subtitle={prev ? `直近${recent.length}試合のミス件数と、最新試合(${fmtDate(last.date)} ${last.school})の前試合比` : '前試合比は2試合以上で表示されます'}>
        {prev && (
          <div className="change-summary">
            <div className="cs cs-up"><b>増えたミス</b><span>{up.length ? up.map((k) => `${k.name}(${fmtSigned(by[k.id].diffFromPrev)})`).join('、') : 'なし'}</span></div>
            <div className="cs cs-down"><b>減ったミス</b><span>{down.length ? down.map((k) => `${k.name}(${fmtSigned(by[k.id].diffFromPrev)})`).join('、') : 'なし'}</span></div>
            <div className="cs cs-flat"><b>変わらず</b><span>{same.length ? same.map((k) => k.name).join('、') : 'なし'}</span></div>
          </div>
        )}
        <div className="recent-scroll">
          <table className="recent-table">
            <thead>
              <tr>
                <th>ミス</th>
                {recent.map((m) => (
                  <th key={m.id}><span>{fmtDate(m.date)}</span><small>{m.school}</small></th>
                ))}
                <th>前試合比</th>
              </tr>
            </thead>
            <tbody>
              {master.map((k) => (
                <tr key={k.id}>
                  <th scope="row">{k.name}</th>
                  {recent.map((m) => {
                    const v = m.mistakes[k.id]
                    return (
                      <td key={m.id} style={{ background: `rgba(37,99,235,${(v / maxCell) * 0.35})` }}>{v}</td>
                    )
                  })}
                  <td><Delta value={by[k.id].diffFromPrev} /></td>
                </tr>
              ))}
              <tr className="total-row">
                <th scope="row">総ミス</th>
                {recent.map((m) => <td key={m.id}>{m.mistakeTotal}</td>)}
                <td><Delta value={prev ? last.mistakeTotal - prev.mistakeTotal : null} /></td>
              </tr>
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
