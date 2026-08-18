const KNOWN_ORDER = ["Sunny", "Cloudy", "Unknown"];

export default function SkyConditionFilter({ available, value, onChange }) {
  if (!available || available.size === 0) return null;

  const options = ["All", ...KNOWN_ORDER.filter((c) => available.has(c))];

  return (
    <div className="filter-row filter-row--start">
      <span className="filter-row__label">Sky condition</span>
      <div className="filter-row__presets" role="group" aria-label="Sky condition filter">
        {options.map((opt) => (
          <button
            key={opt}
            type="button"
            className={`preset-btn${value === opt ? " preset-btn--active" : ""}`}
            onClick={() => onChange(opt)}
          >
            {opt}
          </button>
        ))}
      </div>
    </div>
  );
}
