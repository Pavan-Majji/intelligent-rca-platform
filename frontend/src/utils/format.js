/** Small, pure formatting helpers (easy to test, no React). */

/** "network_delay" -> "Network delay" */
export function humanize(value) {
  if (!value) return "";
  const text = String(value).replace(/[_-]+/g, " ").trim();
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** ISO timestamp -> "10 Dec 2026, 14:05" in the viewer's locale; "-" when empty. */
export function formatDateTime(iso) {
  if (!iso) return "-";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "-";
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(
    date,
  );
}

/** 90 -> "1 min 30 s", 3600 -> "1 h" */
export function formatDuration(totalSeconds) {
  if (!Number.isFinite(totalSeconds) || totalSeconds < 0) return "-";
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = Math.floor(totalSeconds % 60);
  const parts = [];
  if (hours) parts.push(`${hours} h`);
  if (minutes) parts.push(`${minutes} min`);
  if (seconds || parts.length === 0) parts.push(`${seconds} s`);
  return parts.join(" ");
}

/** 0.91234 -> "0.912" */
export function formatScore(score, digits = 3) {
  return Number.isFinite(score) ? score.toFixed(digits) : "-";
}
