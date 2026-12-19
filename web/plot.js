import { num, money, t } from "./ui.js";
export function projection(values, title) {
  const lo = Math.min(0, ...values),
    hi = Math.max(0, ...values),
    range = hi - lo || 1;
  const y = (v) => 12 + (110 * (hi - v)) / range;
  const w = 480 / values.length;
  return `<figure class="projection"><figcaption>${title}</figcaption><svg viewBox="0 0 480 138" role="img" aria-label="${title}" dir="ltr"><line x1="0" y1="${y(0)}" x2="480" y2="${y(0)}" stroke="var(--accent)"/>${values.map((v, i) => `<rect x="${w * (i + 0.1)}" width="${0.8 * w}" y="${Math.min(y(v), y(0))}" height="${Math.abs(y(v) - y(0))}" rx="${Math.min(3, w / 5)}" fill="var(--${v < 0 ? "neg" : "green"})"><title>${num(i + 1)} · ${num(v / 100)}</title></rect>`).join("")}</svg><small>${t("Low", "الأدنى")} ${money(Math.min(...values))} · ${t("High", "الأعلى")} ${money(Math.max(...values))}</small></figure>`;
}
