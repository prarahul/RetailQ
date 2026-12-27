# RetailIQ • scope and acceptance

The analyst owns accurate, timely customer snapshots. The customer owns confirmation of issue resolution. Only synthetic information belongs in this demo. It has no connection to NIQ systems.

| Requirement | Implementation | Test |
|---|---|---|
| Tenant scope | Client.login restricts customer queries and downloads | test_customer |
| Data validation | Transactional batches, rejected row archive and automatic case | test_quarantine |
| Replay control | File digest and per-client transaction ID | test_upload |
| Controlled release | Published JSON aggregate saved per version | test_versions |
| Four deliverable types | Report renderers share the same saved measures | test_formats |
| Resolution | Analyst investigation and cause, customer confirmation | test_case |
| Change review | Request, impact decision and new snapshot | test_changes |
| Breach detection | Periodic worker flags outstanding cases once | test_overdue |

## Design

React → Django sessions and DRF → relational database. Celery uses Redis and the same Django service functions in Compose. SQLite supports the local demo. PostgreSQL supports the optional Compose environment. The project uses a normalized operational schema with aggregate queries. Separate raw and warehouse schemas are future work.

- Client 1:N Batch 1:N Sale and Error. The accepted sale references its client directly. The database enforces unique (client, ref). Rejected lines retain the parsed fields. Original files are not archived.
- Client 1:N Case 1:N Event. Client events also track non-case actions. Activity returns the latest 100 entries. All case comments are customer visible.
- Client 1:N Snapshot. Each release stores totals, never a live pointer. Client 1:N Change with optional released snapshot.
- POST /session/ uses username and password as form fields with the CSRF token obtained from GET /. DELETE /session/ signs out.
- GET /api/{client}/ returns dashboard data. POST the same URL with multipart form fields action and optional note, priority, case or file. Actions are new, Investigating, Comment, Escalate, Resolved, Reopened, Closed, publish, upload, Request change, Approved, Declined and Implemented. For change transitions case holds the change ID.
- GET /api/{client}/{snapshot}.{format} returns xlsx, csv, pptx or pdf. IDs are database keys. Use the authenticated session for every API call.

## Metrics

Revenue sums approved line amounts in whole INR. One transaction is one line. Change is (latest revenue / prior available period revenue − 1) × 100. Missing calendar periods are skipped in the web view. The SQL view uses consecutive calendar months only. Reject rate is rejected / (accepted + rejected). The denominator includes duplicate attempts from different files. SLA uses elapsed hours from creation to latest resolution. P1, P2, P3 and P4 default to 4, 8, 24 and 48 hours. P3 is configurable in admin. Reopening retains the original due time. Within SLA is a count. Overdue means unresolved past due. Refresh to update time-based indicators.

## Operational limits

Single-operator demo. Use a single writer for imports and reporting. No concurrent release guarantee, password reset, business calendar, real SMTP, external delivery receipts, automatic data repair, file attachment support or multi-stage deployment. Scheduled publication is unconditional. A human must verify totals before distributing files externally. Change approval records decisions and publishes the current figures. It cannot rewrite templates. Use separate accounts and permissions, a production server, HTTPS, secure cookie settings, rate limits, protected backups, monitoring and independent access testing before considering real data.
