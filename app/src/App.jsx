import { useEffect, useMemo, useState } from "react";
import FileLoader from "./components/FileLoader.jsx";
import DateRangeFilter from "./components/DateRangeFilter.jsx";
import SkyConditionFilter from "./components/SkyConditionFilter.jsx";
import ColorPicker from "./components/ColorPicker.jsx";
import PredictionChart from "./components/PredictionChart.jsx";
import StatTile from "./components/StatTile.jsx";
import { parsePredictionsCsv, mergeSeries } from "./utils/csv.js";
import { computeStats, formatNumber } from "./utils/stats.js";
import "./App.css";

const MS_PER_DAY = 24 * 60 * 60 * 1000;
const INITIAL_WINDOW_DAYS = 30;

export default function App() {
  const [quantum, setQuantum] = useState(null); // { name, rows }
  const [classical, setClassical] = useState(null);
  const [error, setError] = useState(null);
  const [range, setRange] = useState(null); // { start, end }
  const [skyFilter, setSkyFilter] = useState("All");
  const [colors, setColors] = useState({}); // { actual?, quantum?, classical? } -- unset = default

  const setColor = (key, hex) => {
    setColors((prev) => {
      if (hex === null) {
        const { [key]: _omit, ...rest } = prev;
        return rest;
      }
      return { ...prev, [key]: hex };
    });
  };

  const loadFile = (file, kind) => {
    setError(null);
    file
      .text()
      .then((text) => {
        let rows;
        try {
          rows = parsePredictionsCsv(text);
        } catch (err) {
          setError(`"${file.name}": ${err.message}`);
          return;
        }
        if (rows.length === 0) {
          setError(`"${file.name}" didn't parse into any data rows.`);
          return;
        }
        if (kind === "quantum") {
          setQuantum({ name: file.name, rows });
        } else {
          setClassical({ name: file.name, rows });
        }
      })
      .catch(() => setError(`Could not read "${file.name}".`));
  };

  const merged = useMemo(() => mergeSeries(quantum?.rows, classical?.rows), [quantum, classical]);

  const dataMin = merged.length > 0 ? merged[0].timestamp : null;
  const dataMax = merged.length > 0 ? merged[merged.length - 1].timestamp : null;

  // Whichever file just got (re)loaded or cleared, reset the view from
  // scratch: big files (a full run's worth of 15-min samples) are unreadable
  // as one line chart, so default to the first month, not everything.
  useEffect(() => {
    if (!dataMin || !dataMax) {
      setRange(null);
      return;
    }
    const cappedEnd = new Date(dataMin.getTime() + INITIAL_WINDOW_DAYS * MS_PER_DAY);
    setRange({ start: dataMin, end: cappedEnd < dataMax ? cappedEnd : dataMax });
    setSkyFilter("All");
    // dataMin/dataMax are derived from quantum/classical, so those are the real deps.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [quantum, classical]);

  const skyOptions = useMemo(() => {
    const set = new Set();
    for (const r of merged) if (r.skyCondition) set.add(r.skyCondition);
    return set;
  }, [merged]);

  const filtered = useMemo(() => {
    let result = merged;
    if (range) result = result.filter((r) => r.timestamp >= range.start && r.timestamp <= range.end);
    if (skyFilter !== "All") result = result.filter((r) => r.skyCondition === skyFilter);
    return result;
  }, [merged, range, skyFilter]);

  const quantumStats = useMemo(() => computeStats(filtered, "predictedQuantum"), [filtered]);
  const classicalStats = useMemo(() => computeStats(filtered, "predictedClassical"), [filtered]);

  return (
    <div className="app">
      <header className="app__header">
        <h1>Solar Prediction Viewer</h1>
        <p className="app__subtitle">
          Actual vs. predicted generation from a quantum model, classical models, or both, over an
          adjustable date range. All times shown in US Eastern (plant local time).
        </p>
      </header>

      <section className="loaders">
        <FileLoader
          label="Quantum model predictions"
          hint="predictions.csv or predictions_enhanced.csv (adds the Sunny/Cloudy filter) from a run folder."
          fileName={quantum?.name}
          onFile={(f) => loadFile(f, "quantum")}
          onClear={() => setQuantum(null)}
          accent="var(--series-2)"
        />
        <FileLoader
          label="Classical models"
          hint="Needs Timestamp, Actual_kW, Predicted_kW columns — extra columns are fine and ignored. Sky condition (if any) comes from the quantum file, matched by timestamp."
          fileName={classical?.name}
          onFile={(f) => loadFile(f, "classical")}
          onClear={() => setClassical(null)}
          accent="var(--series-3)"
        />
      </section>

      {error && <div className="app__error">{error}</div>}

      {!quantum && !classical && (
        <div className="empty-state">
          Load a <code>predictions.csv</code> from either section to get started — quantum, classical,
          or both. Loading both compares them on the same chart.
        </div>
      )}

      {(quantum || classical) && range && (
        <>
          <DateRangeFilter
            dataMin={dataMin}
            dataMax={dataMax}
            start={range.start}
            end={range.end}
            onChange={setRange}
          />

          <SkyConditionFilter available={skyOptions} value={skyFilter} onChange={setSkyFilter} />

          <ColorPicker colors={colors} onChange={setColor} />

          <section className="stats-row">
            <StatTile label="Samples in range" value={filtered.length.toLocaleString()} />
            {quantum && (
              <>
                <StatTile
                  label="Quantum MSE"
                  value={formatNumber(quantumStats?.mse)}
                  accent="var(--series-2)"
                />
                <StatTile
                  label="Quantum R²"
                  value={formatNumber(quantumStats?.r2, 3)}
                  accent="var(--series-2)"
                />
              </>
            )}
            {classical && (
              <>
                <StatTile
                  label="Classical MSE"
                  value={formatNumber(classicalStats?.mse)}
                  accent="var(--series-3)"
                />
                <StatTile
                  label="Classical R²"
                  value={formatNumber(classicalStats?.r2, 3)}
                  accent="var(--series-3)"
                />
              </>
            )}
          </section>

          <PredictionChart
            rows={filtered}
            hasQuantum={Boolean(quantum)}
            hasClassical={Boolean(classical)}
            colors={colors}
          />
        </>
      )}
    </div>
  );
}
