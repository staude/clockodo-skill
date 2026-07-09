# Clockodo API — Basics

Authoritative spec: https://docs.clockodo.com/openapi.yaml (a copy is bundled as
`references/openapi.yaml` — grep it for exact schemas when a field is unclear).
The pages at www.clockodo.com/en/api/ are partially outdated; trust the spec.

## Base URL & current versions

```
https://my.clockodo.com/api/<path>
```

Resources are versioned **individually** — there is no single "current" API
version. Legacy unversioned endpoints were decommissioned 2026-05-01.
Current paths (spec version 2026-07-08):

| Resource | Current path |
|---|---|
| Entries | `/v2/entries`, `/v2/entries/{id}` |
| Clock (Stoppuhr) | `/v2/clock`, `/v2/clock/{id}` |
| Entry groups | `/v2/entrygroups` |
| Entry texts | `/v3/entriesTexts` |
| Favorites | `/v2/favorites/{id}/start` |
| Customers | `/v3/customers` |
| Projects | `/v4/projects` (+ `/v4/projects/{id}/complete`, `/v3/projects/{id}/setBilled`, `/v2/projects/{id}/createNextInterval`) |
| Subprojects | `/v3/subprojects` |
| Services | `/v4/services` |
| Lump sum services | `/v4/lumpSumServices` |
| Rates | `/v4/rates` |
| Users | `/v3/users`; current user: `/v4/users/me` |
| Aggregates (user+company) | `/v2/aggregates/users/me` (deprecated but still the only user+company combo call) |
| Teams | `/v3/teams` |
| Access groups | `/v2/accessGroups` |
| Individual user access | `/v2/individualUserAccess/{usersId}/...` |
| Absences | `/v4/absences` |
| Holidays quota | `/v2/holidaysQuota` |
| Holidays carry | `/v3/holidaysCarry` |
| Overtime carry | `/v3/overtimeCarry` |
| Overtime reductions | `/v3/overtimeReductions` |
| Target hours | `/targethours` (unversioned, current) |
| Non-business days/groups | `/v2/nonbusinessDays`, `/v2/nonbusinessGroups`, `/v2/usersNonbusinessDays`, `/v3/usersNonbusinessGroups` |
| Work times | `/v2/workTimes`, `/v2/workTimes/changeRequests` (approve via `/v3/workTimes/changeRequests/{id}/approve`) |
| User reports | `/userreports`, `/userreports/{id}` (unversioned, current) |
| Project reports | `/v4/projects/reports` |
| Subscription | `/v2/subscription` |
| Register | `/register` (POST, creates new Clockodo account) |

Paths are camelCase and case-sensitive (`/v2/holidaysQuota`, `/v4/lumpSumServices`).

## Authentication

Every request needs these headers:

| Header | Value |
|---|---|
| `X-ClockodoApiUser` | Email address of the Clockodo user |
| `X-ClockodoApiKey` | API key (Clockodo → Personal data → API) |
| `X-Clockodo-External-Application` | `name;email` — client identification, required |

Alternative: HTTP Basic Auth (user = email, password = API key); the
External-Application header is still required. The API key inherits the
user's permissions — e.g. revenue and hourly-rate fields only appear for
users with sufficient access rights.

Optional: `Accept-Language: en|de|fr` for localized error messages.

```bash
-H "X-ClockodoApiUser: $CLOCKODO_API_USER" \
-H "X-ClockodoApiKey: $CLOCKODO_API_KEY" \
-H "X-Clockodo-External-Application: my-app;$CLOCKODO_API_USER"
```

## Response envelope

- v3/v4 endpoints wrap payloads: `{"data": {...}}` or `{"data": [...], "paging": {...}}`.
- v2 and unversioned endpoints use resource-named keys, e.g.
  `{"entries": [...], "paging": {...}}`, `{"customer": {...}}`.

## Pagination

List endpoints that paginate (entries, entriesTexts, customers, projects, ...)
take `page` (1-based) and sometimes `items_per_page`, and return:

```json
"paging": {"items_per_page": 2500, "current_page": 1, "count_pages": 3, "count_items": 6100}
```

Loop `page` up to `count_pages` to fetch everything (`clockodo.py get ... --all-pages` does this).

## Filters & sorting

List endpoints accept deepObject-style filters: `filter[users_id]=42`,
`filter[customers_id]=123`, `filter[active]=true`, `filter[billable]=1`.
v3+ list endpoints may also accept `sort` and free-text `search`/`scope`
parameters — grep the spec for the endpoint to see which.

## Dates, times, units

- Timestamps: ISO 8601 in **UTC** with `Z` suffix — `2026-07-09T08:00:00Z`.
- Durations: seconds (entries, work times, target hours sums).
- Mixed units in workforce data: holiday quota/carry in **days**, overtime
  carry in **hours**, absence type 3 (overtime reduction) in hours,
  other absences in days (0.5 steps).

## Errors & rate limits

| Status | Meaning |
|---|---|
| 400 | Invalid/missing parameters — body contains `errors[]` with details |
| 401 | Bad credentials or missing auth headers |
| 403 | Insufficient permissions for this user |
| 404 | Route or resource not found (also: wrong API version path) |
| 410 | Endpoint decommissioned — path version is outdated, check the table above |
| 429 | Rate limited — back off and retry (tiers roughly 900/min up to 20k/day, shared across versions) |

A `410 Gone` almost always means an old endpoint version; a `404 RouteNotFound`
on a list endpoint can also mean a wrong version. Consult the table above or
grep `references/openapi.yaml`.

## Safety conventions for write operations

- DELETE usually deactivates or removes a single resource; entry-group bulk
  edits (`PUT/DELETE /v2/entrygroups`) use a two-step `confirm_key` flow.
- Changing a running clock's duration requires the `duration_before` guard field.
- When experimenting, create entries with a clearly marked text
  (e.g. "TEST — bitte löschen") and delete them afterwards.
