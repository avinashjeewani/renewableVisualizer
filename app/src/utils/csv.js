// Minimal parser for the flat, unquoted CSVs this project writes
// (Timestamp,Actual_kW,Predicted_kW,Residual_kW) — no embedded commas/quotes.
export function parseCsv(text) {
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length === 0) return { columns: [], rows: [] };

  const columns = lines[0].split(",").map((c) => c.trim());
  const rows = lines.slice(1).map((line) => {
    const cells = line.split(",");
    const row = {};
    columns.forEach((col, i) => {
      row[col] = cells[i];
    });
    return row;
  });
  return { columns, rows };
}

// The Python export writes naive strings like "2020-05-02 02:30:00" that are
// actually UTC instants (pandas drops the tz info on export) with no offset
// marker at all. A bare `new Date(...)` on that shape is parsed as browser
// LOCAL time, silently shifting every point. Treat any timestamp with no
// explicit Z/offset suffix as UTC; pass through anything that already has one.
function parseTimestampAssumingUtc(str) {
  if (!str) return new Date(NaN);
  const trimmed = str.trim();
  const hasOffset = /Z$|[+-]\d{2}:?\d{2}$/.test(trimmed);
  const isoish = trimmed.includes("T") ? trimmed : trimmed.replace(" ", "T");
  return new Date(hasOffset ? isoish : `${isoish}Z`);
}

const REQUIRED_PREDICTION_COLUMNS = ["Timestamp", "Actual_kW", "Predicted_kW"];

// Parses a predictions.csv or predictions_enhanced.csv. Only
// Timestamp/Actual_kW/Predicted_kW[/SkyCondition] are read by column name, so
// any other columns (Residual_kW, Irradiance, R0, ClearnessIndex, ...) are
// simply ignored rather than causing a failure — the file just needs to
// *have* the required three, not consist of only them.
// Returns a sorted array of { timestamp, actual, predicted, skyCondition }.
export function parsePredictionsCsv(text) {
  const { columns, rows } = parseCsv(text);
  const missing = REQUIRED_PREDICTION_COLUMNS.filter((c) => !columns.includes(c));
  if (missing.length > 0) {
    throw new Error(
      `Missing required column(s): ${missing.join(", ")}. Found: ${columns.join(", ") || "(no header)"}`
    );
  }

  const hasSkyCondition = columns.includes("SkyCondition");
  const parsed = rows
    .map((r) => ({
      timestamp: parseTimestampAssumingUtc(r.Timestamp),
      actual: Number(r.Actual_kW),
      predicted: Number(r.Predicted_kW),
      skyCondition: hasSkyCondition ? r.SkyCondition || null : null,
    }))
    .filter((r) => !Number.isNaN(r.timestamp.getTime()) && !Number.isNaN(r.actual));
  parsed.sort((a, b) => a.timestamp - b.timestamp);
  return parsed;
}

// Builds the merged rows the chart renders, from whichever file(s) are
// actually loaded — either one alone, or both. When both are present, this
// is a left-join of classical onto the quantum row grid by exact Timestamp
// match, and SkyCondition comes from the quantum/enhanced side (classical
// files aren't expected to carry it). With only classical loaded, its own
// Actual_kW becomes the "actual" series and there's no sky condition to show.
export function mergeSeries(quantumRows, classicalRows) {
  const hasQuantum = (quantumRows?.length ?? 0) > 0;
  const hasClassical = (classicalRows?.length ?? 0) > 0;

  if (hasQuantum) {
    const classicalByTime = new Map();
    for (const r of classicalRows ?? []) {
      classicalByTime.set(r.timestamp.getTime(), r.predicted);
    }
    return quantumRows.map((r) => ({
      timestamp: r.timestamp,
      actual: r.actual,
      predictedQuantum: r.predicted,
      predictedClassical: classicalByTime.has(r.timestamp.getTime())
        ? classicalByTime.get(r.timestamp.getTime())
        : null,
      skyCondition: r.skyCondition,
    }));
  }

  if (hasClassical) {
    return classicalRows.map((r) => ({
      timestamp: r.timestamp,
      actual: r.actual,
      predictedQuantum: null,
      predictedClassical: r.predicted,
      skyCondition: null,
    }));
  }

  return [];
}
