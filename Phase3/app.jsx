import React, { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
const num = (x) => x.toLocaleString("en-IN"),
  date = (s) =>
    new Date(s).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" }) + " IST";
function Table({ rows }) {
  return rows.length ? (
    <table>
      <thead>
        <tr>
          {Object.keys(rows[0]).map((k) => (
            <th key={k}>{k}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i}>
            {Object.values(r).map((v, j) => (
              <td key={j}>{typeof v === "number" ? num(v) : v}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  ) : (
    <small>No records yet</small>
  );
}
async function api(url, data, method = data ? "POST" : "GET") {
  const r = await fetch(url, {
    method,
    body: data,
    headers: {
      "X-CSRFToken": document.cookie.match(/csrftoken=([^;]+)/)?.[1] || "",
    },
  });
  const result = await r.json().catch(() => null);
  if (!r.ok)
    throw Error(
      result?.error ||
        result?.detail ||
        result?.[0] ||
        "Request failed. Refresh and try again.",
    );
  return result;
}
function Sales({ rows }) {
  const [filters, set] = state({}),
    [metric, choose] = state("revenue");
  const keys = ["market", "category", "brand", "month"];
  const fmt = (n) => (metric === "revenue" ? "₹" : "") + num(n);
  const filtered = rows.filter((r) =>
    keys.every((k) => !filters[k] || filters[k] === r[k]),
  );
  function group(list, key) {
    let result = new Map();
    for (let r of list)
      result.set(r[key], (result.get(r[key]) || 0) + r[metric]);
    return Array.from(result);
  }
  let months = group(
    rows.filter((r) =>
      keys.slice(0, 3).every((k) => !filters[k] || filters[k] === r[k]),
    ),
    "month",
  ).sort(([a], [b]) => a.localeCompare(b));
  const peak = Math.max(1, ...months.map((x) => x[1]));
  function rank(key) {
    let pairs = group(filtered, key)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10);
    return (
      <article key={key}>
        <h2>Top {key === "category" ? "categories" : key + "s"}</h2>
        {pairs.map(([name, n]) => (
          <div key={name} className="rank">
            <span>{name}</span>
            <span>{fmt(n)}</span>
            <i style={{ width: (n * 100) / Math.max(pairs[0][1], 1) + "%" }} />
          </div>
        ))}
      </article>
    );
  }
  const sum = (k) => filtered.reduce((a, r) => a + r[k], 0);
  return (
    <>
      <article className="row">
        {keys.map((k) => (
          <label key={k}>
            {k[0].toUpperCase() + k.slice(1)}
            <select
              value={filters[k] || ""}
              onChange={(e) => set({ ...filters, [k]: e.target.value })}
            >
              <option value="">All</option>
              {[...new Set(rows.map((r) => r[k]))].sort().map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
        ))}
        <button className="push" onClick={() => set({})}>
          Clear filters
        </button>
      </article>
      <div className="grid">
        {["revenue", "units", "orders"].map((k) => (
          <article key={k}>
            <small>{k[0].toUpperCase() + k.slice(1)}</small>
            <b>
              {k === "revenue" ? "₹" : ""}
              {num(sum(k))}
            </b>
          </article>
        ))}
        <article>
          <small>Average order value</small>
          <b>
            {sum("orders")
              ? "₹" + num(Math.round(sum("revenue") / sum("orders")))
              : "—"}
          </b>
        </article>
      </div>
      <article>
        <div className="row">
          <h2>Monthly trend</h2>
          <select
            aria-label="Chart metric"
            className="push"
            value={metric}
            onChange={(e) => choose(e.target.value)}
          >
            <option value="revenue">Revenue</option>
            <option value="units">Units</option>
            <option value="orders">Orders</option>
          </select>
        </div>
        <small>
          Choose a month to filter totals and rankings. Select it again to show
          all months.
        </small>
        <div className="plots">
          {months.map(([m, n]) => (
            <button
              key={m}
              className={filters.month === m ? "chosen" : ""}
              onClick={() =>
                set({ ...filters, month: filters.month === m ? "" : m })
              }
            >
              {fmt(n)}
              <i style={{ height: (n * 150) / peak + 2 }} />
              {m}
            </button>
          ))}
        </div>
      </article>
      {filtered.length ? (
        <div className="grid">{keys.slice(0, 3).map(rank)}</div>
      ) : (
        <aside>No sales for these filters.</aside>
      )}
    </>
  );
}
function Schedule({ plan, act }) {
  return (
    <article>
      <h2>Daily portal publication</h2>
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          act("schedule", e.target);
        }}
        key={JSON.stringify(plan)}
      >
        <label>
          <input
            type="checkbox"
            name="enabled"
            defaultChecked={plan?.enabled}
          />{" "}
          Enable daily check
        </label>
        <input
          aria-label="Time in IST"
          type="time"
          required
          name="at"
          defaultValue={plan?.at.slice(0, 5) || "09:00"}
        />{" "}
        IST
        <button>Save schedule</button>
      </form>
      <p>
        {plan?.enabled ? "Enabled" : "Paused"} ·{" "}
        {plan?.last_day ? plan.last_day + " · " + plan.result : "No checks yet"}
      </p>
      <small>
        Runs once per day after the selected time while the launcher is running.
        Only changed snapshots that pass reference checks are published.
        Customers download from this portal.
      </small>
    </article>
  );
}

function App() {
  const [u, U] = state({}),
    [id, I] = state(0),
    [d, D] = state(null),
    page = document.body.dataset.page || "Overview",
    [query, Q] = state(""),
    [filter, F] = state("All"),
    [clock, tick] = state(Date.now()),
    [busy, B] = state(false),
    [msg, M] = state("");
  useEffect(() => {
    let id = setInterval(() => tick(Date.now()), 30000);
    return () => clearInterval(id);
  }, []);
  function session(r) {
    U(r);
    I(
      Number(document.getElementById("client")?.value) ||
        r.clients?.[0]?.id ||
        0,
    );
    D(null);
    M("");
  }
  useEffect(() => {
    api("/session/")
      .then(session)
      .catch((e) => M(e.message));
  }, []);
  let url = "/api/" + id + "/";
  useEffect(() => {
    let live = true;
    if (id)
      api(url + (page === "Analytics" ? "?analytics=1" : ""))
        .then((x) => live && D(x))
        .catch((e) => M(e.message));
    return () => {
      live = false;
    };
  }, [id]);
  async function act(action, form, t) {
    if (busy) return;
    B(true);
    let data = form ? new FormData(form) : new FormData();
    data.set("action", action);
    if (t) data.set("case", t.id);
    try {
      let x = await api(url, data);
      if (document.querySelector("#client")?.value != id) return;
      D(x);
      if (action !== "schedule") form?.reset();
      M(
        action === "upload"
          ? "Import processed. Review the batch totals."
          : action === "publish"
            ? "Snapshot #" +
              x.reports[0].id +
              " published to the customer portal."
            : "Saved successfully.",
      );
    } catch (e) {
      M(e.message);
    } finally {
      B(false);
    }
  }
  if (!u.user && !msg && u.staff === undefined && document.querySelector("nav"))
    return <main>Loading workspace…</main>;
  if (!u.user)
    return (
      <section>
        <h1>RetailIQ</h1>
        <p>Sign in to your retail workspace</p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            api("/session/", new FormData(e.target))
              .then(() => location.replace("/"))
              .catch((x) => M(x.message));
          }}
        >
          <label>
            Username
            <input name="username" required />
          </label>
          <label>
            Password
            <input name="password" type="password" required />
          </label>
          <button className="primary">Sign in</button>
        </form>
        <p className="warn">{msg}</p>
      </section>
    );
  let { months = [], quality = [], stores = [], products = [] } = d?.data || {},
    last = months.at(-1),
    prev = months.at(-2),
    open =
      d?.cases.filter((t) => !["Closed", "Resolved"].includes(t.status)) || [],
    bad = quality.reduce((n, x) => n + x.rejected, 0),
    peak = months.reduce((n, x) => Math.max(n, x.revenue), 1);
  const late = (t) => !t.resolved && Date.parse(t.due) < clock;
  const visible = (d?.cases || [])
    .filter(
      (t) =>
        [t.title, t.id, t.owner]
          .join(" ")
          .toLowerCase()
          .includes(query.toLowerCase()) &&
        (filter === "All" ||
          filter === t.status ||
          filter === t.priority ||
          (filter === "Open" && open.includes(t)) ||
          (filter === "Overdue" && late(t)) ||
          (filter === "Escalated" && t.escalated)),
    )
    .sort(
      (a, b) =>
        Number(!!a.resolved) - Number(!!b.resolved) ||
        Date.parse(a.due) - Date.parse(b.due),
    );
  return (
    <>
      <main>
        <small>
          {u.staff ? "ANALYST · LIVE DATA" : "CUSTOMER · PUBLISHED DATA"} /
          SYNTHETIC DEMO
        </small>
        <h1>
          {u.clients.find((x) => x.id === id)?.name} ·{" "}
          {page === "Analytics" ? "Sales analytics" : page}
        </h1>
        {msg && <aside role="status">{msg}</aside>}
        {d && (
          <>
            {page === "Overview" && (
              <>
                <div className="grid">
                  {[
                    [
                      "Revenue · " + (last?.month || ""),
                      "₹" + num(last?.revenue || 0),
                    ],
                    [
                      "Change vs prior period",
                      prev
                        ? ((last.revenue / prev.revenue - 1) * 100).toFixed(1) +
                          "%"
                        : "—",
                    ],
                    ["Open cases", open.length],
                    ["Rejected rows", bad],
                  ].map(([k, v]) => (
                    <article key={k}>
                      <small>{k}</small>
                      <b>{v}</b>
                    </article>
                  ))}
                </div>
                <article>
                  <div className="row">
                    <h2>Monthly performance</h2>
                    {u.staff && (
                      <a
                        className="push"
                        href={"/?client=" + id + "&page=Analytics"}
                      >
                        Explore sales →
                      </a>
                    )}
                  </div>
                  <Table
                    rows={months.map((x) => ({
                      Period: x.month,
                      "Revenue (₹)": x.revenue,
                      Trend: (
                        <i style={{ width: (100 * x.revenue) / peak + "%" }} />
                      ),
                      Units: x.units,
                      Orders: x.orders,
                    }))}
                  />
                </article>
                <div className="grid">
                  {[stores, products].map((a, i) => (
                    <article key={i}>
                      <h2>Top {i ? "products" : "stores"} · all periods</h2>
                      <Table
                        rows={[...a]
                          .sort((x, y) => y.revenue - x.revenue)
                          .slice(0, 10)}
                      />
                    </article>
                  ))}
                </div>
              </>
            )}
            {page === "Analytics" && u.staff && <Sales rows={d.insights} />}
            {page === "Support" && (
              <>
                <div className="grid">
                  {[
                    ["Open", open.length],
                    [
                      "Overdue",
                      open.filter((t) => new Date(t.due) < new Date()).length,
                    ],
                    ["Resolved or closed", d.cases.length - open.length],
                    [
                      "Within SLA",
                      d.cases.filter(
                        (t) =>
                          t.resolved && new Date(t.resolved) <= new Date(t.due),
                      ).length,
                    ],
                  ].map(([k, v]) => (
                    <article key={k}>
                      <small>{k}</small>
                      <b>{v}</b>
                    </article>
                  ))}
                </div>
                <article>
                  <h2>Raise a request</h2>
                  <form
                    className="row"
                    onSubmit={(e) => {
                      e.preventDefault();
                      act("new", e.target);
                    }}
                  >
                    <input
                      name="note"
                      placeholder="Describe the issue"
                      maxLength="180"
                      required
                    />
                    <select name="priority" defaultValue="P3">
                      {["P1", "P2", "P3", "P4"].map((p) => (
                        <option key={p}>{p}</option>
                      ))}
                    </select>
                    <button className="primary">Create case</button>
                  </form>
                </article>
                <article className="row">
                  <input
                    placeholder="Search cases or owners"
                    value={query}
                    onChange={(e) => Q(e.target.value)}
                  />
                  <select
                    aria-label="Case filter"
                    value={filter}
                    onChange={(e) => F(e.target.value)}
                  >
                    {[
                      "All",
                      "Open",
                      "Overdue",
                      "Escalated",
                      "P1",
                      "P2",
                      "P3",
                      "P4",
                      "New",
                      "Investigating",
                      "Resolved",
                      "Closed",
                      "Reopened",
                    ].map((f) => (
                      <option key={f}>{f}</option>
                    ))}
                  </select>
                </article>
                {visible.length === 0 && (
                  <aside>No cases match this view.</aside>
                )}
                {visible.map((t) => (
                  <article className={late(t) ? "late" : ""} key={t.id}>
                    <small>
                      #{t.id} • {t.priority} • {t.status} •{" "}
                      {t.owner || "Unassigned"} {t.escalated && "• Escalated"}
                    </small>
                    <h2>{t.title}</h2>
                    {!t.resolved && (
                      <p className={late(t) ? "warn" : "status"}>
                        {Math.ceil(Math.abs(Date.parse(t.due) - clock) / 60000)}{" "}
                        min {late(t) ? "overdue" : "remaining"}
                      </p>
                    )}
                    <span
                      className={
                        new Date(t.due) <
                        (t.resolved ? new Date(t.resolved) : new Date())
                          ? "warn"
                          : ""
                      }
                    >
                      Resolution due {date(t.due)}
                    </span>
                    {d.events
                      .filter((x) => x.case_id === t.id)
                      .reverse()
                      .map((x) => (
                        <p key={x.id}>
                          <time>
                            {date(x.created)} · {x.actor}
                          </time>{" "}
                          {x.note}
                        </p>
                      ))}
                    <form
                      className="row"
                      onSubmit={(e) => {
                        e.preventDefault();
                        act(e.nativeEvent.submitter.value, e.target, t);
                      }}
                    >
                      <input name="note" placeholder="Comment or root cause" />
                      {[
                        "Comment",
                        ...(u.staff
                          ? ["New", "Reopened"].includes(t.status)
                            ? ["Investigating", "Escalate"]
                            : t.status === "Investigating"
                              ? ["Resolved", "Escalate"]
                              : []
                          : t.status === "Resolved"
                            ? ["Closed", "Reopened"]
                            : []),
                      ].map((a) => (
                        <button key={a} value={a}>
                          {a}
                        </button>
                      ))}
                    </form>
                  </article>
                ))}
              </>
            )}
            {page === "Reports" && u.staff && (
              <article className="row">
                <span className={d.current ? "status" : "warn"}>
                  {d.current
                    ? "Latest snapshot matches workspace data"
                    : "Review changes before publishing"}
                </span>
                <a className="push" href={"/quality/?client=" + id}>
                  Open quality audit →
                </a>
              </article>
            )}
            {page === "Reports" && (
              <article>
                <div className="row">
                  <h2>Published snapshots</h2>
                  {u.staff && (
                    <button
                      className="primary push"
                      disabled={busy}
                      onClick={() => act("publish")}
                    >
                      Publish snapshot
                    </button>
                  )}
                </div>
                {d.reports.map((r) => (
                  <p className="row" key={r.id}>
                    #{r.id} · {date(r.created)}{" "}
                    <small>
                      {r.receipt__downloaded
                        ? "Customer download · " +
                          date(r.receipt__downloaded) +
                          " · " +
                          r.receipt__format
                        : "Available in portal"}
                    </small>
                    {["xlsx", "pdf", "pptx", "csv"].map((x) => (
                      <a key={x} href={url + r.id + "." + x}>
                        {x.toUpperCase()}
                      </a>
                    ))}
                  </p>
                ))}
              </article>
            )}
            {page === "Reports" && u.staff && (
              <Schedule plan={d.plan} act={act} />
            )}
            {page === "Changes" && (
              <>
                <article>
                  <h2>Report changes</h2>
                  <form
                    className="row"
                    onSubmit={(e) => {
                      e.preventDefault();
                      act("Request change", e.target);
                    }}
                  >
                    <input
                      name="note"
                      placeholder="Requested change"
                      required
                      maxLength="200"
                    />
                    <button className="primary">Request change</button>
                  </form>
                </article>
                {d.changes.map((x) => (
                  <article key={x.id}>
                    <small>
                      #{x.id} · {x.status}{" "}
                      {x.snapshot_id && " · Report #" + x.snapshot_id}
                    </small>
                    <h2>{x.summary}</h2>
                    <p>{x.impact}</p>
                    {u.staff &&
                      ["Requested", "Approved"].includes(x.status) && (
                        <form
                          className="row"
                          onSubmit={(e) => {
                            e.preventDefault();
                            act(e.nativeEvent.submitter.value, e.target, x);
                          }}
                        >
                          <input
                            name="note"
                            placeholder="Impact or release notes"
                            required
                          />
                          {(x.status === "Approved"
                            ? ["Implemented"]
                            : ["Approved", "Declined"]
                          ).map((a) => (
                            <button key={a} value={a}>
                              {a === "Implemented"
                                ? "Mark implemented and publish"
                                : a}
                            </button>
                          ))}
                        </form>
                      )}
                  </article>
                ))}
              </>
            )}
            {page === "Activity" && (
              <article>
                <h2>Latest 100 events</h2>
                {d.events.map((x) => (
                  <p key={x.id}>
                    <time>
                      {date(x.created)} · {x.actor}
                    </time>{" "}
                    {x.note}
                  </p>
                ))}
              </article>
            )}
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
