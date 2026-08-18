// MSE/R2 over paired (actual, predicted) values, ignoring rows where
// predicted is null (e.g. classical series not present for that timestamp).
export function computeStats(rows, predictedKey) {
  const pairs = rows.filter(
    (r) => r[predictedKey] !== null && r[predictedKey] !== undefined && !Number.isNaN(r[predictedKey])
  );
  const n = pairs.length;
  if (n === 0) return null;

  let sumActual = 0;
  let sumSqErr = 0;
  for (const r of pairs) sumActual += r.actual;
  const mean = sumActual / n;

  let sumSqTotal = 0;
  for (const r of pairs) {
    const err = r.actual - r[predictedKey];
    sumSqErr += err * err;
    const dev = r.actual - mean;
    sumSqTotal += dev * dev;
  }

  const mse = sumSqErr / n;
  const r2 = sumSqTotal === 0 ? null : 1 - sumSqErr / sumSqTotal;
  return { mse, r2, n };
}

export function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return value.toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}
