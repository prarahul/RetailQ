import React, { useState as state } from "react";
const n = (v) => v.toLocaleString("en-IN"),
  palette = ["#047862", "#4d73ce", "#dd9137", "#825bc4", "#27aeb8", "#a1adba"];
const period = (i) => new Date(Date.UTC(2024, i, 1)).toISOString().slice(0, 7);
function scenario() {
  let data = [];
  for (let i = 0; i < 36; i++)
    for (let [j, market] of [
      "North",
      "West",
      "East",
      "South",
      "Central",
    ].entries())
      for (let s = 0; s < 24; s++) {
        let orders = Math.round(
          (82 + 12 * j + 17 * (s % 7)) *
            (1 + i * 0.009) *
            [0.92, 0.91, 1, 0.96, 1.03, 1, 1.08, 1.06, 1.1, 1.28, 1.36, 1.16][
              i % 12
            ] *
            (1 + 0.13 * Math.sin(s * 43 + i * 8 + j)) *
            (i === 26 ? 0.53 : 1),
        );
        let units =
          orders + Math.round(orders * (0.28 + 0.12 * Math.cos(s + i + j)));
        data.push({
          month: period(i),
          market,
          category: [
            "Bakery",
            "Snacks",
            "Drinks",
            "Laundry",
            "Cosmetics",
            "Staples",
          ][Math.floor(s / 4)],
          brand: "Label " + (1 + Math.floor(s / 2)),
          sku: 101 + s,
          orders,
          units,
          revenue: units * (35 + 13 * s + 2 * Math.floor(i / 6)),
        });
      }
  return data;
}
const sample = scenario();
function group(a, key, m = "revenue") {
  const totals = new Map();
  for (let r of a) totals.set(r[key], (totals.get(r[key]) || 0) + r[m]);
  return [...totals].sort((a, b) => b[1] - a[1]);
}
function csv(rows, source) {
  const fields = [
    "month",
    "market",
    "category",
    "brand",
    "sku",
    "revenue",
    "orders",
    "units",
  ];
  const q = (x) => '"' + String(x).replaceAll('"', '""') + '"';
  const body = [fields, ...rows.map((r) => fields.map((f) => r[f]))]
    .map((row) => row.map(q).join(","))
    .join("\r\n");
  let a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([body], { type: "text/csv" }));
  a.download = source + "-synthetic-INR.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
export default function Sales({ rows, range, resetRange }) {
  const [mode, change] = state("Account"),
    [f, set] = state({}),
    [m, metric] = state("revenue"),
    [picked, pick] = state(""),
    [line, toggle] = state(true),
    [part, mix] = state("brand");
  const keys = ["market", "category", "brand"];
  const data = mode === "Account" ? rows : sample;
  const filtered = data.filter((r) =>
    keys.every((k) => !f[k] || f[k] === r[k]),
  );
  const visible = filtered.filter((r) => range(r.month));
  const byMonth = new Map(group(filtered, "month", m)),
    months = [...new Set(visible.map((r) => r.month))].sort();
  const month = months.includes(picked) ? picked : months.at(-1);
  const selected = visible.filter(
    (r) => !months.includes(picked) || r.month === month,
  );
  const sum = (k) => selected.reduce((a, r) => a + r[k], 0);
  let total = sum(m),
    fmt = (v) => (m === "revenue" ? "₹" : "") + n(v),
    pct = (v) => (total ? ((100 * v) / total).toFixed(1) + "%" : "—");
  function growth(offset) {
    if (!month) return null;
    let d = new Date(month + "-01T00:00Z");
    d.setUTCMonth(d.getUTCMonth() - offset);
    let prev = byMonth.get(d.toISOString().slice(0, 7));
    return prev ? 100 * (byMonth.get(month) / prev - 1) : null;
  }
  function delta(g) {
    return g === null
      ? "No baseline"
      : (g > 0 ? "↑ " : g < 0 ? "↓ " : "") + Math.abs(g).toFixed(1) + "%";
  }
  const peak = Math.max(1, ...months.map((k) => byMonth.get(k)));
  const points = months.map((k, i) => [
    months.length === 1 ? 320 : 20 + (i * 600) / (months.length - 1),
    174 - (152 * byMonth.get(k)) / peak,
  ]);
  let slices = group(selected, part, m);
  if (slices.length > 6)
    slices = [
      ...slices.slice(0, 5),
      ["Other", slices.slice(5).reduce((a, x) => a + x[1], 0)],
    ];
  let angle = 0;
  let gradient = slices
    .map(([k, v], i) => {
      let start = angle;
      angle += (360 * v) / (total || 1);
      return palette[i] + " " + start + "deg " + angle + "deg";
    })
    .join(",");
  function ranks(key, title, low = false) {
    let a = group(selected, key, m);
    if (low) a.reverse();
    return (
      <article>
        <h2>{title}</h2>
        {a.slice(0, 6).map(([k, v]) => (
          <div className="rank" key={k}>
            <span>
              {key === "sku" ? "SKU " : ""}
              {k}
            </span>
            <span>
              {fmt(v)} · {pct(v)}
            </span>
            <i
              style={{
                width: (100 * v) / Math.max(1, ...a.map((x) => x[1])) + "%",
              }}
            />
          </div>
        ))}
      </article>
    );
  }
  const clear = () => {
    set({});
    pick("");
    resetRange();
  };
  const leader = group(selected, "market", m)[0];
  const anomalies = months.filter((k) => {
    let prev = [...byMonth.keys()]
      .filter((x) => x < k)
      .sort()
      .slice(-6)
      .map((x) => byMonth.get(x))
      .sort((a, b) => a - b);
    if (prev.length < 3) return false;
    let mid =
      (prev[Math.floor((prev.length - 1) / 2)] +
        prev[Math.floor(prev.length / 2)]) /
      2;
    return Math.abs(byMonth.get(k) - mid) > mid * 0.35;
  });
  return (
    <>
      <article className="row">
        <label>
          Source
          <select
            aria-label="Source"
            value={mode}
            onChange={(e) => {
              if(e.target.value.startsWith("real-")){location.href="/history/?source="+e.target.value.slice(5);return}change(e.target.value);
              clear();
            }}
          >
            <option>Account</option>
            <option>36-month scenario</option><optgroup label="Historical datasets">{Object.entries({olist:'Olist',uci:'UCI Online Retail II',walmart:'Walmart',journey:'Complete Journey',instacart:'Instacart'}).map(([k,name])=><option key={k} value={'real-'+k}>{name}</option>)}</optgroup>
          </select>
        </label>
        {keys.map((k, i) => (
          <label key={k}>
            {k[0].toUpperCase() + k.slice(1)}
            <select
              value={f[k] || ""}
              onChange={(e) => {
                pick("");
                set({
                  ...Object.fromEntries(keys.slice(0, i).map((a) => [a, f[a]])),
                  [k]: e.target.value,
                });
              }}
            >
              <option value="">All</option>
              {[
                ...new Set(
                  data
                    .filter((r) =>
                      keys.slice(0, i).every((a) => !f[a] || f[a] === r[a]),
                    )
                    .map((r) => r[k]),
                ),
              ]
                .sort()
                .map((x) => (
                  <option key={x}>{x}</option>
                ))}
            </select>
          </label>
        ))}
        <button onClick={clear}>Clear filters</button>
        <button
          className="primary push"
          disabled={!selected.length}
          onClick={() => csv(selected, mode)}
        >
          Export filtered CSV
        </button>
      </article>
      {mode !== "Account" && (
        <aside>
          Independent synthetic scenario · 2024–2026 · Seasonal demand, price
          changes and a simulated March 2026 disruption. Excluded from customer
          reports.
        </aside>
      )}
      {!selected.length ? (
        <article>
          <h2>No sales in this period</h2>
          <p>Reset the filters or switch to the 36-month scenario.</p>
          <button onClick={clear}>Reset selection</button>
        </article>
      ) : (
        <>
          <div className="grid">
            {[
              ["Revenue", "₹" + n(sum("revenue"))],
              ["Units", n(sum("units"))],
              ["Orders", n(sum("orders"))],
              [
                "Average order",
                "₹" + n(Math.round(sum("revenue") / sum("orders"))),
              ],
            ].map(([k, v]) => (
              <article key={k}>
                <small>{k}</small>
                <b>{v}</b>
              </article>
            ))}
          </div>
          <div className="split">
            <article>
              <div className="row">
                <h2>Monthly trend</h2>
                <select
                  aria-label="Measure"
                  className="push"
                  value={m}
                  onChange={(e) => metric(e.target.value)}
                >
                  <option value="revenue">Revenue</option>
                  <option value="units">Units</option>
                  <option value="orders">Orders</option>
                </select>
                <button onClick={() => toggle(!line)}>
                  {line ? "Bars" : "Line"}
                </button>
              </div>
              <p className="trendtext">
                {month} · {fmt(byMonth.get(month))} &nbsp; MoM{" "}
                {delta(growth(1))} &nbsp; YoY {delta(growth(12))}
              </p>
              <svg
                viewBox="0 0 640 205"
                width="100%"
                aria-label="Monthly sales"
              >
                {[22, 60, 98, 136, 174].map((y) => (
                  <path key={y} stroke="#e4ecf2" d={"M 0 " + y + " H640"} />
                ))}
                {line && (
                  <polyline
                    fill="none"
                    stroke="#0b9279"
                    strokeWidth="3.5"
                    points={points.map((p) => p.join(",")).join(" ")}
                  />
                )}
                {points.map(([x, y], i) => (
                  <g
                    key={i}
                    className="point"
                    fill={month === months[i] ? "#df8737" : "#0a846f"}
                    onClick={() => pick(picked === months[i] ? "" : months[i])}
                  >
                    <title>
                      {months[i]} · {fmt(byMonth.get(months[i]))}
                    </title>
                    {line ? (
                      <circle cx={x} cy={y} r="6" />
                    ) : (
                      <rect
                        x={x - Math.min(17, 230 / months.length)}
                        width={Math.min(34, 460 / months.length)}
                        y={y}
                        height={174 - y}
                        rx="3"
                      />
                    )}
                  </g>
                ))}
                <text x="2" y="201">
                  {months[0]}
                </text>
                <text x="635" y="201" textAnchor="end">
                  {months.at(-1)}
                </text>
              </svg>
              <label>
                Focus totals and rankings
                <select
                  value={months.includes(picked) ? picked : ""}
                  onChange={(e) => pick(e.target.value)}
                >
                  <option value="">Entire range</option>
                  {months.map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              <small>
                Growth compares the highlighted month with the same filters one
                month and one year earlier, including prior periods outside the
                range.
              </small>
            </article>
            <article>
              <div className="row">
                <h2>Share of selection</h2>
                <select
                  aria-label="Share dimension"
                  className="push"
                  value={part}
                  onChange={(e) => mix(e.target.value)}
                >
                  <option value="brand">Brand</option>
                  <option value="category">Category</option>
                </select>
              </div>
              <div
                className="ring"
                style={{
                  background: total
                    ? "conic-gradient(" + gradient + ")"
                    : "#eee",
                }}
              >
                <span>{m}</span>
              </div>
              {slices.map(([k, v], i) => (
                <div className="row legend" key={k}>
                  <i style={{ background: palette[i], width: 12 }} />
                  {k}
                  <span className="push">{pct(v)}</span>
                </div>
              ))}
            </article>
          </div>
          <article>
            <h2>Analyst findings</h2>
            {leader[1] === total ? (
              <p>
                {leader[0]} is the only market with {m} in this selection.
              </p>
            ) : (
              <p>
                {leader[0]} leads with {pct(leader[1])} of selected {m}.
              </p>
            )}
            <p>
              {growth(1) !== null
                ? month +
                  " " +
                  m +
                  " " +
                  (growth(1) < 0
                    ? "fell"
                    : growth(1) > 0
                      ? "rose"
                      : "was unchanged") +
                  " " +
                  Math.abs(growth(1)).toFixed(1) +
                  "% versus the prior month."
                : "Prior month unavailable for this selection."}
            </p>
            <p className={anomalies.length ? "warn" : ""}>
              {anomalies.length
                ? "Review " + anomalies.join(", ")
                : "No flags in eligible months."}
            </p>
            <small>
              Flags indicate a deviation above 35% from the median of the
              preceding 3–6 observed months. Check source coverage and seasonal
              promotions before drawing conclusions.
            </small>
          </article>
          <div className="grid">
            {ranks("market", "Regional comparison")}
            {ranks("category", "Category contribution")}
            {ranks("brand", "Brand share")}
          </div>
          <div className="grid">
            {ranks("sku", "Top products")}
            {ranks("sku", "Bottom products", true)}
          </div>
        </>
      )}
    </>
  );
}
