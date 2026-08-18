import { useEffect, useRef, useState } from "react";
import { DEFAULT_COLORS, isValidHex } from "../utils/colors.js";

const FIELDS = [
  { key: "actual", label: "Actual" },
  { key: "quantum", label: "Predicted (Hybrid Model)" },
  { key: "classical", label: "Predicted (Classical SVR)" },
];

function ColorField({ label, value, onChange, onReset, isCustom }) {
  const [draft, setDraft] = useState(value);
  const hexInputRef = useRef(null);

  useEffect(() => {
    // Sync from outside (e.g. Reset, or the color-wheel input) but don't
    // stomp on a hex code the user is actively mid-typing in this field.
    if (document.activeElement !== hexInputRef.current) {
      setDraft(value);
    }
  }, [value]);

  const commitIfValid = (next) => {
    setDraft(next);
    const candidate = next.startsWith("#") ? next : `#${next}`;
    if (isValidHex(candidate)) onChange(candidate);
  };

  return (
    <div className="color-field">
      <input
        type="color"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-label={`${label} color swatch`}
      />
      <input
        ref={hexInputRef}
        type="text"
        className="color-field__hex"
        value={draft}
        onChange={(e) => commitIfValid(e.target.value)}
        placeholder={value}
        spellCheck={false}
        aria-label={`${label} hex code`}
      />
      <span className="color-field__label">{label}</span>
      {isCustom && (
        <button type="button" className="color-field__reset" onClick={onReset}>
          Reset
        </button>
      )}
    </div>
  );
}

export default function ColorPicker({ colors, onChange }) {
  return (
    <div className="filter-row filter-row--start">
      <span className="filter-row__label">Line colors</span>
      <div className="color-picker-row">
        {FIELDS.map(({ key, label }) => (
          <ColorField
            key={key}
            label={label}
            value={colors[key] || DEFAULT_COLORS[key]}
            isCustom={Boolean(colors[key])}
            onChange={(hex) => onChange(key, hex)}
            onReset={() => onChange(key, null)}
          />
        ))}
      </div>
    </div>
  );
}
