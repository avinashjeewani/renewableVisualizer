export default function FileLoader({ label, hint, fileName, onFile, onClear, accent }) {
  const handleChange = (e) => {
    const file = e.target.files?.[0];
    if (file) onFile(file);
    e.target.value = "";
  };

  return (
    <div className="file-loader">
      <div className="file-loader__head">
        <span className="file-loader__swatch" style={{ backgroundColor: accent }} />
        <span className="file-loader__label">{label}</span>
      </div>
      {fileName ? (
        <div className="file-loader__loaded">
          <span className="file-loader__filename" title={fileName}>
            {fileName}
          </span>
          {onClear && (
            <button type="button" className="file-loader__clear" onClick={onClear}>
              Remove
            </button>
          )}
        </div>
      ) : (
        <label className="file-loader__input">
          <input type="file" accept=".csv" onChange={handleChange} />
          <span>Choose predictions.csv</span>
        </label>
      )}
      {hint && <p className="file-loader__hint">{hint}</p>}
    </div>
  );
}
