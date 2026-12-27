import React, { useState as state } from "react";
const submit = (act, name, t) => (e) => {
  e.preventDefault();
  act(name, e.currentTarget, t);
};
const date = (x) =>
  new Date(x).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" }) + " IST";
function field(name, label, value = "", area = false, required = true) {
  const props = {
    name,
    defaultValue: value,
    required,
    maxLength: area ? 2000 : 150,
  };
  return (
    <label key={name}>
      {label}
      {area ? <textarea rows="3" {...props} /> : <input {...props} />}
    </label>
  );
}
export function Work({ t, d, staff, act }) {
  const r = d.routes?.find((x) => x.case_id === t.id) || {};
  const [brief,setBrief]=state("");
  const rating = d.surveys.find((x) => x.case_id === t.id);
  return (
    <>
      {rating ? (
        <aside>
          Customer rating · {rating.score}/5 &nbsp; {rating.feedback}
        </aside>
      ) : (
        !staff &&
        t.resolved && (
          <form className="row" onSubmit={submit(act, "survey", t)}>
            <label>
              How satisfied were you?
              <select name="score" required defaultValue="">
                <option value="">Choose 1–5</option>
                {[5, 4, 3, 2, 1].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <input
              name="feedback"
              placeholder="Optional feedback"
              maxLength="1000"
            />
            <button>Submit rating</button>
          </form>
        )
      )}
      {staff && (
        <details className="invest">
          <summary>
            Analyst tools · {r.department || "Route case"} ·{" "}
            {r.topic || "Classify"} · Private notes
          </summary>
          <button type="button" disabled={brief==="Preparing…"} onClick={async()=>{
            setBrief("Preparing…");
            try{
              const response=await fetch("/brief/ticket/"+t.id+"/",{method:"POST",headers:{"X-CSRFToken":document.cookie.match(/csrftoken=([^;]+)/)?.[1]||""}});
              setBrief((await response.json()).text)
            }catch{setBrief("Refresh and try again.")}
          }}>Draft handover &amp; resolution steps</button>
          <div role="status" style={{whiteSpace:"pre-line"}}>{brief}</div>
          <form
            key={JSON.stringify([r, t.owner])}
            onSubmit={submit(act, "route", t)}
            className="stack"
          >
            <div className="grid">
              <label>
                Query type
                <select name="topic" defaultValue={r.topic}>
                  {d.topics.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
              <label>
                Department
                <select name="department" defaultValue={r.department}>
                  {d.teams.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
              <label>
                Assigned analyst
                <input
                  list="staffnames"
                  name="owner"
                  required
                  maxLength="80"
                  defaultValue={t.owner}
                />
              </label>
            </div>
            {field("cause", "Root cause", r.cause, true, false)}
            <div className="grid">
              {field(
                "correction",
                "Corrective action",
                r.correction,
                true,
                false,
              )}
              {field(
                "prevention",
                "Preventive action",
                r.prevention,
                true,
                false,
              )}
            </div>
            <button>Save assignment and analysis</button>
          </form>
          <h3>Internal notes · staff only</h3>
          {d.notes
            .filter((x) => x.case_id === t.id)
            .map((x) => (
              <p key={x.id}>
                <time>
                  {date(x.created)} · {x.author}
                </time>{" "}
                {x.body}
              </p>
            ))}
          <form className="row" onSubmit={submit(act, "internal", t)}>
            <input
              name="body"
              required
              maxLength="2000"
              placeholder="Staff-only note"
            />
            <button>Add private note</button>
          </form>
        </details>
      )}
      <p>
        <small>
          Customer conversation · replies and resolution summaries are visible
          to the customer.
        </small>
      </p>
    </>
  );
}
export function Account({ d, act, range }) {
  const p = d.profile || {},
    c = d.contract,
    s = d.schedule;
  const ratings = d.surveys.filter((x) => range(x.created));
  const rated = ratings.filter((x) => x.score >= 4).length;
  const events = d.events.filter((x) => x.case_id && range(x.created));
  return (
    <>
      <div className="grid">
        <article>
          <small>Account manager</small>
          <b>{c?.manager__name || "Unassigned"}</b>
        </article>
        <article>
          <small>Live CSAT · 4 or 5 stars</small>
          <b>
            {ratings.length
              ? ((rated * 100) / ratings.length).toFixed(1) + "%"
              : "No ratings"}
          </b>
          <small>
            {rated} satisfied / {ratings.length} surveys in range
          </small>
        </article>
        <article>
          <small>Plan milestones completed</small>
          <b>
            {d.goals.filter((x) => x.progress === 100).length} /{" "}
            {d.goals.length}
          </b>
        </article>
      </div>
      <div className="split">
        <article>
          <h2>Customer profile</h2>
          {c ? (
            <form
              className="stack"
              key={JSON.stringify([p, c])}
              onSubmit={submit(act, "profile")}
            >
              <div className="grid">
                {field("contact", "Primary contact", p.contact)}
                {field("region", "Market / region", p.region)}
              </div>
              <div className="grid">
                {field("channel", "Communication channel", p.channel)}
                <label>
                  Account manager
                  <select name="manager" defaultValue={c.manager_id}>
                    {d.people.map((x) => (
                      <option key={x.id} value={x.id}>
                        {x.name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              {field(
                "requirements",
                "Customer delivery requirements",
                p.requirements,
                true,
              )}
              <button className="primary">Save profile</button>
            </form>
          ) : (
            <p>Contract missing. Load the Phase 1 service records.</p>
          )}
        </article>
        <article>
          <h2>Contract and service targets</h2>
          <p>
            {c?.start} – {c?.end}
          </p>
          <p>
            {s?.report__title} · {s?.frequency} · {s?.deadline} IST
          </p>
          {d.targets.map((x) => (
            <p className="row" key={x.metric}>
              {x.metric}
              <span className="push status">{x.target_pct}%</span>
            </p>
          ))}
          <small>Portal scheduling is managed separately under Reports.</small>
        </article>
      </div>
      <article>
        <h2>Joint Business Plan</h2>
        <p>{c?.businessplan__objective}</p>
        {d.goals.map((g) => (
          <form
            key={g.id}
            className="row milestone"
            onSubmit={submit(act, "progress")}
          >
            <input type="hidden" name="item" value={g.id} />
            <span>
              {g.goal} · {g.owner} · {g.due}
            </span>
            <progress max="100" value={g.progress} />
            <input
              aria-label="Progress"
              name="progress"
              type="number"
              required
              min="0"
              max="100"
              defaultValue={g.progress}
            />
            %<button>Update</button>
          </form>
        ))}
        <form className="row" onSubmit={submit(act, "goal")}>
          <input
            name="goal"
            required
            maxLength="180"
            placeholder="New milestone"
          />
          <input name="owner" placeholder="Owner" required maxLength="90" />
          <input type="date" aria-label="Due date" name="due" required />
          <button>Add milestone</button>
        </form>
      </article>
      <div className="grid">
        <article>
          <h2>Communication history</h2>
          {events.length
            ? events.map((x) => (
                <p key={x.id}>
                  <time>
                    #{x.case_id} · {x.actor} · {date(x.created)}
                  </time>{" "}
                  {x.note}
                </p>
              ))
            : "No ticket messages in this range."}
        </article>
        <article>
          <h2>Survey feedback</h2>
          {ratings.length
            ? ratings.map((x) => (
                <p key={x.id}>
                  #{x.case_id} · {x.score}/5 · {x.feedback || "No comment"}
                </p>
              ))
            : "Customers can rate a case once it is resolved."}
        </article>
      </div>
    </>
  );
}
export function Guides({ d, act }) {
  const [q, set] = state("");
  const items = [
    ...d.guides,
    ...d.procedures.map((x) => ({
      title: x.name,
      author: x.department__name,
      procedure: x.procedure,
    })),
    ...[
      [
        "Reconcile a sales shortfall",
        "1. Confirm customer, period and original report ID.\n2. Compare expected and loaded totals in Quality audit.\n3. Investigate rejected rows and missing references. Import only verified corrections.\n4. Recheck revenue, units and orders. Save the audit.\n5. Publish the corrected snapshot and confirm all months match.",
      ],
      [
        "Triage and handoff",
        "1. Confirm the impact and due time.\n2. Classify the request. Route feed errors to Quality, defects to Engineering and report revisions to BI.\n3. Record the owner and evidence privately. Reply with a next-update time.\n4. Escalate before the deadline if blocked.",
      ],
      [
        "Close a customer case",
        "1. Record the root cause and corrective and preventive actions privately.\n2. Verify the result against the original request.\n3. Enter a customer-safe summary and resolve.\n4. Ask the customer to confirm closure or reopen and leave feedback.",
      ],
    ].map(([title, procedure]) => ({
      title,
      procedure,
      author: "RetailIQ SOP",
    })),
  ].filter((x) =>
    (x.title + " " + x.procedure + " " + x.author)
      .toLowerCase()
      .includes(q.toLowerCase()),
  );
  return (
    <>
      <article className="row">
        <input
          placeholder="Search procedures and solutions"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        {items.length} results
      </article>
      <div className="split">
        <div>
          {items.map((x, i) => (
            <article key={x.title + i}>
              <details>
                <summary>
                  {x.title} · {x.author}
                </summary>
                <p style={{ whiteSpace: "pre-line" }}>{x.procedure}</p>
              </details>
            </article>
          ))}
          {!items.length && (
            <aside>No matching guides. Try a topic or department.</aside>
          )}
        </div>
        <article style={{ alignSelf: "start" }}>
          <h2>Document a resolution</h2>
          <form className="stack" onSubmit={submit(act, "guide")}>
            {field("title", "Title")}
            {field("procedure", "Steps and verification", "", true)}
            <small>Staff only · scoped to this customer</small>
            <button className="primary">Save guide</button>
          </form>
        </article>
      </div>
    </>
  );
}
export function Inbox({ d, id, staff }) {
  const [q, set] = state(""),
    [type, filter] = state("All");
  const now = Date.now(),
    items = [];
  for (let t of d.cases) {
    let status = t.resolved
      ? "Resolved"
      : Date.parse(t.due) < now
        ? "Overdue"
        : t.escalated
          ? "Escalated"
          : Date.parse(t.due) - now < 7200000
            ? "Due soon"
            : "Open";
    items.push([
      "Case",
      status + " · #" + t.id + " " + t.title,
      "Support",
      t.id,
      t.owner + " " + t.priority + " " + t.status,
    ]);
  }
  for (let r of d.reports)
    items.push([
      "Report",
      "Snapshot #" + r.id + " · " + date(r.created),
      "Reports",
    ]);
  for (let x of d.changes)
    items.push(["Change", x.status + " · " + x.summary, "Changes"]);
  for (let x of d.events)
    items.push(["Activity", x.actor + " · " + x.note, "Activity"]);
  if (staff) {
    for (let x of d.goals)
      if (x.progress < 100)
        items.unshift([
          "Plan",
          "Due " + x.due + " · " + x.goal + " · " + x.owner,
          "Account",
        ]);
    if (!d.current)
      items.unshift([
        "Quality",
        "Workspace differs from the latest snapshot. Review before publishing.",
        "Quality",
      ]);
  }
  let results = items.filter(
    (x) =>
      (type === "All" || type === x[0]) &&
      x.join(" ").toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <>
      <article className="row">
        <input
          placeholder="Search cases, owners, reports, changes and activity"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <select
          aria-label="Result type"
          value={type}
          onChange={(e) => filter(e.target.value)}
        >
          {["All", ...new Set(items.map((x) => x[0]))].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        {results.length} results
      </article>
      <article>
        <h2>Notifications and search · all dates</h2>
        {!results.length && (
          <p>No results. Clear your search or change the type.</p>
        )}
        {results.slice(0, 150).map(([kind, label, page, t], i) => (
          <a
            className="notice"
            key={i}
            href={
              page === "Quality"
                ? "/quality/?client=" + id
                : "/?client=" + id + "&page=" + page + (t ? "&ticket=" + t : "")
            }
          >
            <small>{kind}</small>
            {label}
          </a>
        ))}
        {results.length > 150 && (
          <small>
            Showing 150 results. Narrow the search to find older records.
          </small>
        )}
      </article>
    </>
  );
}
