// レーダーチャートの項目名を、スマートフォンでも読みやすいよう複数行に分割する。
// 表示上の改行だけで、項目名そのものは変更しない。
export function wrapLabel(name) {
  const att = name.indexOf('アタッカー')
  if (att >= 0) {
    const lines = [name.slice(0, att), 'アタッカー']
    const rest = name.slice(att + 5)
    if (rest) lines.push(rest)
    return lines
  }
  for (const key of ['コーナー', 'ミス']) {
    const i = name.indexOf(key)
    if (i > 0) return [name.slice(0, i), name.slice(i)]
  }
  if (name === 'バックバック') return ['バック', 'バック']
  return [name]
}
