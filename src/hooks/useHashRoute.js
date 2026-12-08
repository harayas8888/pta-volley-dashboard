import { useEffect, useState } from 'react'

// #/overall  #/team  #/school/学校名  (ハッシュ方式なのでNetlifyの追加設定なしでURL共有できる)
const PAGES = ['overall', 'team', 'school']

function parse() {
  const h = window.location.hash.replace(/^#\/?/, '')
  const [page, ...rest] = h.split('/')
  const param = rest.length ? decodeURIComponent(rest.join('/')) : null
  return { page: PAGES.includes(page) ? page : 'overall', param }
}

export const hrefFor = (page, param) => `#/${page}${param ? '/' + encodeURIComponent(param) : ''}`

export function useHashRoute() {
  const [route, setRoute] = useState(parse)
  useEffect(() => {
    const onChange = () => {
      setRoute(parse())
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}
