// 表示用のフォーマット関数。値が無い(null)ときは「0」ではなく「—」を表示する。
export const DASH = '—'

// Excelの表示と同じく「四捨五入(5は切り上げ)」で丸める(例: 6.25% → 6.3%)
const roundHalfUp = (v, digits) => {
  const k = 10 ** digits
  return (Math.sign(v) * Math.round(Math.abs(v) * k + 1e-9) / k).toFixed(digits)
}

export const fmtPct = (v, digits = 1) => (v == null ? DASH : `${roundHalfUp(v * 100, digits)}%`)
export const fmtNum = (v, digits = 0) => (v == null ? DASH : roundHalfUp(Number(v), digits))
export const fmtAvg = (v) => fmtNum(v, 1)

export function fmtSigned(v) {
  if (v == null) return DASH
  const magnitude = roundHalfUp(Math.abs(v), 1).replace(/\.0$/, '')
  if (v > 0) return `+${magnitude}`
  if (v < 0) return `−${magnitude}`
  return '±0'
}

export function fmtDate(iso) {
  if (!iso) return DASH
  const [, m, d] = iso.split('-')
  return `${Number(m)}/${Number(d)}`
}

export function fmtDateFull(iso) {
  if (!iso) return DASH
  const [y, m, d] = iso.split('-')
  return `${y}/${Number(m)}/${Number(d)}`
}

export const RESULT_LABEL = { win: '勝ち', loss: '負け', draw: '引き分け' }
