// ヒートマップの色(Excelの3色スケールと同じ考え方: 0=白 / 最大の半分=中間色 / 最大=濃色)
const lerp = (a, b, t) => Math.round(a + (b - a) * t)
const mix = (c1, c2, t) => `rgb(${lerp(c1[0], c2[0], t)},${lerp(c1[1], c2[1], t)},${lerp(c1[2], c2[2], t)})`

const SCALES = {
  blue: { mid: [157, 195, 230], dark: [30, 90, 168] },
  orange: { mid: [248, 196, 150], dark: [217, 98, 15] },
}

export function heatColor(ratio, max, tone = 'blue') {
  if (ratio == null || !max) return { background: '#f1f4f9', color: '#6b7a90', dark: false }
  const t = Math.min(ratio / max, 1)
  const s = SCALES[tone]
  const white = [255, 255, 255]
  const bg = t <= 0.5 ? mix(white, s.mid, t / 0.5) : mix(s.mid, s.dark, (t - 0.5) / 0.5)
  const dark = t > 0.62
  return { background: bg, color: dark ? '#ffffff' : '#0f2547', dark }
}
