import { hrefFor } from '../hooks/useHashRoute'
import { fmtDateFull } from '../utils/format'

const TABS = [
  { page: 'overall', label: '全体分析' },
  { page: 'team', label: '自チーム分析' },
  { page: 'school', label: '他校分析' },
]

export default function Layout({ meta, page, children }) {
  return (
    <div className="app">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true" />
            <div>
              <strong>{meta ? meta.teamName : ''} PTAバレー</strong>
              <small>分析レポート</small>
            </div>
          </div>
          <nav className="tabs" aria-label="画面切り替え">
            {TABS.map((t) => (
              <a key={t.page} href={hrefFor(t.page)} className={`tab ${page === t.page ? 'active' : ''}`} aria-current={page === t.page ? 'page' : undefined}>
                {t.label}
              </a>
            ))}
          </nav>
        </div>
      </header>
      <main className="main">{children}</main>
      <footer className="footer">
        {meta ? (
          <p>
            データ更新日 {fmtDateFull(meta.generatedAt.slice(0, 10))}(最新試合 {fmtDateFull(meta.latestMatchDate)} / 全{meta.counts.matches}試合)
          </p>
        ) : null}
        <p>PTAバレーメンバー向けの内部資料です。URLの転送はご遠慮ください。</p>
      </footer>
    </div>
  )
}
