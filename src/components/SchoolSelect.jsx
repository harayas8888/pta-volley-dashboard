export default function SchoolSelect({ schools, value, onChange }) {
  return (
    <label className="select-wrap">
      <span className="select-label">学校を選ぶ</span>
      <select className="select" value={value} onChange={(e) => onChange(e.target.value)} aria-label="学校を選択">
        {schools.map((s) => (
          <option key={s.id} value={s.id}>
            {s.name}
          </option>
        ))}
      </select>
    </label>
  )
}
