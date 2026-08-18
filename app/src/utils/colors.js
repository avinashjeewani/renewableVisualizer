// Matches the --series-1/2/3 tokens in index.css. Kept as plain hex here too
// because <input type="color"> needs a real hex value, not a CSS var.
export const DEFAULT_COLORS = {
  actual: "#2a78d6",
  quantum: "#eb6834",
  classical: "#1baf7a",
};

const HEX_RE = /^#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})$/;

export function isValidHex(value) {
  return HEX_RE.test(value.trim());
}
