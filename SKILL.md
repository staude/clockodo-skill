---
name: clockodo
description: >-
  Work with the Clockodo time tracking service via its REST API: read and
  create time entries, start/stop the clock (Stoppuhr), manage customers,
  projects, services and rates, query absences, holidays, overtime, target
  hours and work times, and build reports (daily/weekly/monthly sums,
  billing exports, project reports). Use this skill whenever the user
  mentions Clockodo, time tracking / Zeiterfassung, logging or booking hours,
  "Stunden buchen", "Zeiten auswerten", starting or stopping a timer, or
  wants any data that lives in Clockodo (worked hours, vacation days,
  overtime, project budgets) — even if they don't say "API".
---

# Clockodo API

Talk to Clockodo at `https://my.clockodo.com/api/...`. The bundled CLI
handles auth, pagination and rate-limit retries for every endpoint:

```bash
python3 scripts/clockodo.py get /v2/entries \
  -p time_since=2026-07-01T00:00:00Z -p time_until=2026-07-31T23:59:59Z --all-pages
python3 scripts/clockodo.py post /v2/clock -d '{"customers_id":123,"services_id":1,"billable":1}'
python3 scripts/clockodo.py me | clock | customers | projects | services | users
```

Requires env vars `CLOCKODO_API_USER` (email) and `CLOCKODO_API_KEY`
(Clockodo → Persönliche Daten → API). If they're missing, ask the user for
them instead of guessing. Needs `requests` (`pip install requests --break-system-packages`).
Raw curl works too — the three required headers are in `references/basics.md`.

## Before your first call

Read `references/basics.md`. It contains the two things that most often go
wrong: the **per-resource version table** (resources are versioned
individually — entries are v2, customers v3, projects/services v4, some
endpoints unversioned; a 410/404 means wrong version, not a missing
resource) and the auth/pagination/filter conventions.

Then read the reference for your domain:

| You're working on | Read |
|---|---|
| Time entries, clock/Stoppuhr, entry groups, entry texts, favorites | `references/timekeeping.md` |
| Customers, projects, subprojects, services, lump sum services, rates | `references/masterdata.md` |
| Absences, vacation/holidays, overtime, target hours, work times, non-business days | `references/workforce.md` |
| Users, teams, access rights, user reports, aggregates, webhooks, subscription | `references/users-reports.md` |

For exact field lists, enums or anything the references leave open, grep the
bundled authoritative OpenAPI spec: `references/openapi.yaml`
(e.g. `grep -n "EntryV2:" -A 40 references/openapi.yaml`).

## Conventions that matter

- All timestamps are ISO 8601 **UTC** (`2026-07-09T08:00:00Z`). The user
  thinks in local time (typically Europe/Berlin) — convert on the way in
  and out, and say so in your answers.
- Durations are seconds. Billability: 0 = not billable, 1 = billable,
  2 = already billed.
- `GET /v2/entries` requires `time_since` and `time_until`.
- IDs first: to create entries you need `customers_id` (and usually
  `services_id`) — look them up by name via the customers/services lists
  rather than asking the user for numeric IDs.

## Safe write operations

Reading is always safe. For writes: create test data with a clearly marked
text ("TEST — bitte löschen") when experimenting and delete it afterwards;
never DELETE or bulk-edit (entrygroups use a two-step `confirm_key` flow)
real data unless the user explicitly asked for exactly that; when in doubt,
show the user what you're about to change first.

## Typical recipes

**Report "how much did I work this week":** `GET /v2/entries` with the week's
range (+ `filter[users_id]` if needed, `--all-pages`), sum `duration` per
day/customer/project in a small Python snippet, present in hours. Cross-check
totals with `GET /userreports/{usersId}?year=YYYY&type=3` (day-level sums)
when the user wants official numbers including absences/overtime.

**Start/stop the timer:** `POST /v2/clock` with `customers_id`, `services_id`,
`billable` (+ optional `projects_id`, `text`); stop with
`DELETE /v2/clock/{id}` where `{id}` comes from the running clock
(`GET /v2/clock` → `running.id`).

**Billing export:** entries with `filter[billable]=1` for the period, group
by customer/project, multiply seconds by `hourly_rate` where present; mark
billed afterwards only if the user asks (PUT each entry `billable: 2`, or
`/v3/projects/{id}/setBilled` for whole projects).

**Vacation/overtime status:** `references/workforce.md` — combine
`/v2/holidaysQuota`, `/v3/holidaysCarry`, `/v4/absences` (type enums there),
or read the year's summary from `/userreports/{id}`.
