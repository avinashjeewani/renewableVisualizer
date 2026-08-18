import {
  ResponsiveContainer,
  ComposedChart,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  Line,
  Brush,
} from "recharts";
import { TIME_ZONE } from "../utils/timezone.js";
import { DEFAULT_COLORS } from "../utils/colors.js";

// Always US Eastern (the plant's local time), not the viewer's browser zone.
const dateFormatter = new Intl.DateTimeFormat("en-US", {
  timeZone: TIME_ZONE,
  month: "short",
  day: "numeric",
});
const dateTimeFormatter = new Intl.DateTimeFormat("en-US", {
  timeZone: TIME_ZONE,
  month: "short",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

// Sensor noise (and occasional model output) can dip slightly below zero,
// which isn't physically meaningful for generation — floor it at 0 for display.
function clampToZero(value) {
  return value === null || value === undefined ? value : Math.max(0, value);
}

// The underlying data has real multi-hour-to-multi-month holes (sensor/export
// gaps), not just the routine ~1hr blip seen once a day. Anything wider than
// this gets treated as a genuine gap; it sits comfortably above the routine
// ~1-1.5hr daily blips so those still connect normally.
const GAP_BREAK_MS = 2 * 60 * 60 * 1000; // 2 hours

// Positions points by sequential index instead of real elapsed time, so a
// 754-day hole in the data collapses to one thin break instead of eating
// three-quarters of the chart as blank canvas (the same trick stock charts
// use to skip weekends/holidays). Real gaps still get a genuine break in the
// line (a null-valued row) rather than a misleading bridge across them.
function buildChartData(rows) {
  const data = [];
  let index = 0;
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    data.push({
      index,
      timestamp: r.timestamp.getTime(),
      actual: clampToZero(r.actual),
      predictedQuantum: clampToZero(r.predictedQuantum),
      predictedClassical: clampToZero(r.predictedClassical),
    });
    index++;
    const next = rows[i + 1];
    if (next && next.timestamp.getTime() - r.timestamp.getTime() > GAP_BREAK_MS) {
      data.push({
        index,
        timestamp: r.timestamp.getTime() + 1,
        actual: null,
        predictedQuantum: null,
        predictedClassical: null,
      });
      index++;
    }
  }
  return data;
}

function pickTickIndices(data, count = 7) {
  if (data.length === 0) return [];
  if (data.length <= count) return data.map((d) => d.index);
  const step = (data.length - 1) / (count - 1);
  const ticks = new Set();
  for (let i = 0; i < count; i++) ticks.add(data[Math.round(i * step)].index);
  return [...ticks];
}

function CustomTooltip({ active, payload, label, indexToTimestamp }) {
  if (!active || !payload || payload.length === 0) return null;
  const ts = indexToTimestamp.get(label);
  if (ts === undefined) return null;
  return (
    <div className="chart-tooltip">
      <div className="chart-tooltip__time">{dateTimeFormatter.format(new Date(ts))} ET</div>
      {payload.map((entry) => (
        <div className="chart-tooltip__row" key={entry.dataKey}>
          <span className="chart-tooltip__key" style={{ backgroundColor: entry.color }} />
          <span className="chart-tooltip__value">
            {entry.value === null || entry.value === undefined ? "—" : `${entry.value.toFixed(1)} kW`}
          </span>
          <span className="chart-tooltip__name">{entry.name}</span>
        </div>
      ))}
    </div>
  );
}

export default function PredictionChart({ rows, hasQuantum, hasClassical, colors = {} }) {
  const actualColor = colors.actual || DEFAULT_COLORS.actual;
  const quantumColor = colors.quantum || DEFAULT_COLORS.quantum;
  const classicalColor = colors.classical || DEFAULT_COLORS.classical;
  const data = buildChartData(rows);
  const indexToTimestamp = new Map(data.map((d) => [d.index, d.timestamp]));
  const tickIndices = pickTickIndices(data);
  const formatIndexTick = (idx) => {
    const ts = indexToTimestamp.get(idx);
    return ts === undefined ? "" : dateFormatter.format(new Date(ts));
  };

  return (
    <div className="chart-card">
      <ResponsiveContainer width="100%" height={420}>
        <ComposedChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="var(--gridline)" vertical={false} />
          <XAxis
            dataKey="index"
            type="number"
            domain={[0, Math.max(0, data.length - 1)]}
            ticks={tickIndices}
            tickFormatter={formatIndexTick}
            stroke="var(--baseline)"
            tick={{ fill: "var(--muted)", fontSize: 12 }}
            tickLine={false}
          />
          <YAxis
            width={56}
            domain={[0, "auto"]}
            allowDataOverflow={false}
            stroke="var(--baseline)"
            tick={{ fill: "var(--muted)", fontSize: 12 }}
            tickLine={false}
            axisLine={false}
            label={{ value: "kW", angle: -90, position: "insideLeft", fill: "var(--muted)", fontSize: 12 }}
          />
          <Tooltip
            content={<CustomTooltip indexToTimestamp={indexToTimestamp} />}
            cursor={{ stroke: "var(--muted)", strokeWidth: 1 }}
          />
          <Legend iconType="plainline" wrapperStyle={{ fontSize: 13, color: "var(--text-secondary)" }} />
          <Line
            type="monotone"
            dataKey="actual"
            name="Actual"
            stroke={actualColor}
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, stroke: "var(--surface-1)", strokeWidth: 2 }}
            isAnimationActive={false}
          />
          {hasQuantum && (
            <Line
              type="monotone"
              dataKey="predictedQuantum"
              name="Predicted (Hybrid Model)"
              stroke={quantumColor}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, stroke: "var(--surface-1)", strokeWidth: 2 }}
              isAnimationActive={false}
            />
          )}
          {hasClassical && (
            <Line
              type="monotone"
              dataKey="predictedClassical"
              name="Predicted (Classical SVR)"
              stroke={classicalColor}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, stroke: "var(--surface-1)", strokeWidth: 2 }}
              isAnimationActive={false}
            />
          )}
          <Brush
            dataKey="index"
            height={28}
            stroke={actualColor}
            fill="var(--surface-1)"
            tickFormatter={formatIndexTick}
            travellerWidth={8}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
