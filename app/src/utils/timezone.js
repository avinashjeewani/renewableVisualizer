// The plant (FIU, Florida) runs on US Eastern time, so that's the timezone
// charts and date pickers display in, regardless of the browser's own zone.
export const TIME_ZONE = "America/New_York";

// Offset (in minutes, e.g. -240 for EDT) of `timeZone` at the instant `date`.
// Standard trick: read the timezone's wall-clock fields for `date`, reinterpret
// those same fields as if they were UTC, and diff against the real instant.
function getTimeZoneOffsetMinutes(date, timeZone) {
  const dtf = new Intl.DateTimeFormat("en-US", {
    timeZone,
    hour12: false,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  const parts = {};
  for (const p of dtf.formatToParts(date)) parts[p.type] = p.value;
  const hour = parts.hour === "24" ? "00" : parts.hour;
  const asUtc = Date.UTC(
    Number(parts.year),
    Number(parts.month) - 1,
    Number(parts.day),
    Number(hour),
    Number(parts.minute),
    Number(parts.second)
  );
  return (asUtc - date.getTime()) / 60000;
}

// "YYYY-MM-DD" (as shown in an <input type="date">) -> the UTC instant of
// that calendar date's midnight (or end-of-day) in US Eastern time, DST-aware.
// A date <input> can fire onChange with an empty or partially-typed value
// mid-edit, so an incomplete/invalid string must fail quietly (NaN date)
// rather than throw — Intl.DateTimeFormat.formatToParts throws on an
// already-invalid Date, so that path is short-circuited here.
export function easternDateStringToUtc(dateStr, endOfDay = false) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dateStr ?? "");
  if (!match) return new Date(NaN);
  const [, y, m, d] = match.map(Number);
  const h = endOfDay ? 23 : 0;
  const mi = endOfDay ? 59 : 0;
  const s = endOfDay ? 59 : 0;
  const guessUtc = new Date(Date.UTC(y, m - 1, d, h, mi, s));
  if (Number.isNaN(guessUtc.getTime())) return guessUtc;
  const offsetMin = getTimeZoneOffsetMinutes(guessUtc, TIME_ZONE);
  return new Date(guessUtc.getTime() - offsetMin * 60000);
}

// A Date -> "YYYY-MM-DD" in US Eastern, for <input type="date"> values.
export function toEasternInputDate(date) {
  const dtf = new Intl.DateTimeFormat("en-CA", { timeZone: TIME_ZONE });
  return dtf.format(date); // en-CA formats as YYYY-MM-DD
}
