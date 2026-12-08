export const Loading = () => <div className="state">読み込み中…</div>
export const ErrorState = ({ message }) => (
  <div className="state state-error">
    <strong>データを読み込めませんでした</strong>
    <p>{message}</p>
    <p>public/data にJSONが配置されているか確認してください(README参照)。</p>
  </div>
)
