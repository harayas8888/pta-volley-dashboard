// Excelの傾向メモを、文章を書き換えずにそのまま表示する(改行のみ反映)
export default function MemoBox({ title, text, emptyText = 'メモは未登録です。', tone = 'blue' }) {
  return (
    <div className={`memo memo-${tone}`}>
      <h3 className="memo-title">{title}</h3>
      {text ? <p className="memo-text">{text}</p> : <p className="memo-empty">{emptyText}</p>}
    </div>
  )
}
