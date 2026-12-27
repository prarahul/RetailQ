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
function App() {
  const [u, U] = state({}),
    [id, I] = state(0),
    [d, D] = state(null),
    [page, P] = state("Overview"),
    [msg, M] = state("");
  function session(r) {
    U(r);
    I(r.clients?.[0]?.id || 0);
    D(null);
    M("");
    P("Overview");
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
      api(url)
        .then((x) => live && D(x))
        .catch((e) => M(e.message));
    return () => {
      live = false;
    };
  }, [id]);
  async function act(action, form, t) {
    let data = form ? new FormData(form) : new FormData();
    data.set("action", action);
    if (t) data.set("case", t.id);
    try {
      let x = await api(url, data);
      if (document.querySelector("#client")?.value != id) return;
      D(x);
      form?.reset();
      M(
        action === "upload"
          ? "Import processed. Review the batch totals."
          : "Saved successfully.",
      );
    } catch (e) {
      M(e.message);
    }
  }
  if (!u.user)
    return (
      <section>
        <h1>RetailIQ</h1>
        <p>Sign in to your retail workspace</p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            api("/session/", new FormData(e.target))
              .then(session)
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
  return (
    <>
      <header>
        <strong>
          Retail<em>IQ</em>
        </strong>{" "}
        / Operations <span className="push">{u.user}</span>
        <select
          id="client"
          value={id}
          onChange={(e) => {
            D(null);
            I(+e.target.value);
            M("");
          }}
        >
          {u.clients.map((x) => (
            <option key={x.id} value={x.id}>
              {x.name}
            </option>
          ))}
        </select>
        <button onClick={() => api("/session/", null, "DELETE").then(session)}>
          Sign out
        </button>
      </header>
      <main>
        <small>
          {u.staff
            ? "ANALYST   /   LIVE DATA"
            : "CUSTOMER   /   PUBLISHED DATA"}{" "}
          • SYNTHETIC DEMO
        </small>
        <h1>{u.clients.find((x) => x.id === id)?.name} workspace</h1>
        <nav>
          {[
            "Overview",
            "Quality",
            "Support",
            "Reports",
            "Changes",
            "Activity",
          ].map((x) => (
            <button
              key={x}
              className={page === x ? "active" : ""}
              onClick={() => {
                P(x);
                M("");
              }}
            >
              {x}
            </button>
          ))}
        </nav>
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
                  <h2>Monthly performance</h2>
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
            {page === "Quality" && (
              <>
                {u.staff && (
                  <article>
                    <h2>Import transactions</h2>
                    <form
                      className="row"
                      onSubmit={(e) => {
                        e.preventDefault();
                        act("upload", e.target);
                      }}
                    >
                      <input name="file" type="file" accept=".csv" required />
                      <button className="primary">Import CSV</button>
                    </form>
                    <p>ref, date, store, sku, units, rupees</p>
                  </article>
                )}
                <article>
                  <h2>Batch reconciliation</h2>
                  <Table rows={quality} />
                </article>
                {u.staff && (
                  <article>
                    <h2>Rejected rows · latest 100</h2>
                    <Table rows={d.errors} />
                  </article>
                )}
              </>
            )}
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
                {d.cases.map((t) => (
                  <article key={t.id}>
                    <small>
                      #{t.id} • {t.priority} • {t.status} •{" "}
                      {t.owner || "Unassigned"} {t.escalated && "• Escalated"}
                    </small>
                    <h2>{t.title}</h2>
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
            {page === "Reports" && (
              <article>
                <div className="row">
                  <h2>Published snapshots</h2>
                  {u.staff && (
                    <button
                      className="primary push"
                      onClick={() => act("publish")}
                    >
                      Publish snapshot
                    </button>
                  )}
                </div>
                {d.reports.map((r) => (
                  <p className="row" key={r.id}>
                    #{r.id} · {date(r.created)}{" "}
                    {["xlsx", "pdf", "pptx", "csv"].map((x) => (
                      <a key={x} href={url + r.id + "." + x}>
                        {x.toUpperCase()}
                      </a>
                    ))}
                  </p>
                ))}
              </article>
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
