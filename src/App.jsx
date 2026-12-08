import { useEffect } from 'react'
import Layout from './components/Layout'
import { ErrorState, Loading } from './components/States'
import OverallPage from './pages/OverallPage'
import SchoolPage from './pages/SchoolPage'
import TeamPage from './pages/TeamPage'
import { useDashboardData } from './hooks/useDashboardData'
import { useHashRoute } from './hooks/useHashRoute'

const TITLES = { overall: '全体分析', team: '自チーム分析', school: '他校分析' }

export default function App() {
  const { loading, error, data } = useDashboardData()
  const { page, param } = useHashRoute()

  useEffect(() => {
    document.title = data ? `${TITLES[page]} | ${data.meta.title}` : 'PTAバレー分析レポート'
  }, [page, data])

  if (loading) return <Layout page={page}><Loading /></Layout>
  if (error) return <Layout page={page}><ErrorState message={error} /></Layout>

  const { meta, overall, team, schools, matches } = data
  return (
    <Layout meta={meta} page={page}>
      {page === 'overall' && <OverallPage meta={meta} overall={overall} />}
      {page === 'team' && <TeamPage meta={meta} team={team} />}
      {page === 'school' && <SchoolPage meta={meta} schools={schools} matches={matches} param={param} />}
    </Layout>
  )
}
