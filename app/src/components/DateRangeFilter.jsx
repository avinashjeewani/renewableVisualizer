import { toEasternInputDate, easternDateStringToUtc } from "../utils/timezone.js";

const toInputDate = toEasternInputDate;

const PRESETS = [
  { label: "Last 7 days", days: 7 },
  { label: "Last 30 days", days: 30 },
  { label: "Last 90 days", days: 90 },
  { label: "All data", days: null },
];

export default function DateRangeFilter({ dataMin, dataMax, start, end, onChange }) {
  const applyPreset = (days) => {
    if (days === null) {
      onChange({ start: dataMin, end: dataMax });
      return;
    }
    const presetStart = new Date(dataMax.getTime() - days * 24 * 60 * 60 * 1000);
    onChange({ start: presetStart < dataMin ? dataMin : presetStart, end: dataMax });
  };

  const isActivePreset = (days) => {
    if (days === null) {
      return start.getTime() === dataMin.getTime() && end.getTime() === dataMax.getTime();
    }
    const presetStart = new Date(dataMax.getTime() - days * 24 * 60 * 60 * 1000);
    const expectedStart = presetStart < dataMin ? dataMin : presetStart;
    return Math.abs(start.getTime() - expectedStart.getTime()) < 60 * 1000 && end.getTime() === dataMax.getTime();
  };

  return (
    <div className="filter-row">
      <div className="filter-row__presets" role="group" aria-label="Date range presets">
        {PRESETS.map((p) => (
          <button
            key={p.label}
            type="button"
            className={`preset-btn${isActivePreset(p.days) ? " preset-btn--active" : ""}`}
            onClick={() => applyPreset(p.days)}
          >
            {p.label}
          </button>
        ))}
      </div>
      <div className="filter-row__custom">
        <label className="custom-range-field">
          <span>From</span>
          <input
            type="date"
            value={toInputDate(start)}
            min={toInputDate(dataMin)}
            max={toInputDate(end)}
            onChange={(e) => {
              const next = easternDateStringToUtc(e.target.value, false);
              if (!Number.isNaN(next.getTime())) onChange({ start: next, end });
            }}
          />
        </label>
        <label className="custom-range-field">
          <span>To</span>
          <input
            type="date"
            value={toInputDate(end)}
            min={toInputDate(start)}
            max={toInputDate(dataMax)}
            onChange={(e) => {
              const next = easternDateStringToUtc(e.target.value, true);
              if (!Number.isNaN(next.getTime())) onChange({ start, end: next });
            }}
          />
        </label>
      </div>
    </div>
  );
}
