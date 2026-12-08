import { useEffect, useState } from 'react'

// public/data/*.json を読み込む。学校名や数値はすべてJSON側にあり、プログラムには書かない。
const FILES = ['meta', 'overall', 'team', 'schools', 'matches']

export function useDashboardData() {
  const [state, setState] = useState({ loading: true, error: null, data: null })

  useEffect(() => {
    let alive = true
    const base = import.meta.env.BASE_URL
    Promise.all(
      FILES.map((f) =>
        fetch(`${base}data/${f}.json`, { cache: 'no-cache' }).then((r) => {
          if (!r.ok) throw new Error(`${f}.json を読み込めませんでした (${r.status})`)
          return r.json()
        }),
      ),
    )
      .then(([meta, overall, team, schools, matches]) => {
        if (alive) setState({ loading: false, error: null, data: { meta, overall, team, schools: schools.schools, matches: matches.matches } })
      })
      .catch((e) => alive && setState({ loading: false, error: e.message, data: null }))
    return () => {
      alive = false
    }
  }, [])

  return state
}
