# Clockodo API — Timekeeping Resources (v2/v3)

Verified against OpenAPI spec version 2026-07-08. Legacy `/api/entries` etc. were decommissioned May 1, 2026.
Base URL: `https://my.clockodo.com/api`. Auth headers: see `basics.md`.
All timestamps: ISO 8601 UTC with `Z`, e.g. `2021-06-30T12:34:56Z`.

## Billability values (used everywhere)

| Value | Meaning | Allowed in |
|---|---|---|
| 0 | Not billable | everywhere |
| 1 | Billable | everywhere |
| 2 | Billed (as filter: returns only billed entries) | entry update, filters, entrygroups |
| 12 | Billable **or** billed | entry update + `filter[billable]` on entries only |

POST `/v2/entries` accepts only 0/1; entrygroups (filter + bulk edit) accept only 0/1/2.

## Common `filter[...]` parameters (GET /v2/entries, entrygroups)

| Param | Type | Meaning |
|---|---|---|
| `filter[users_id]` | int | By co-worker |
| `filter[customers_id]` | int | By customer |
| `filter[projects_id]` | int | By project |
| `filter[subprojects_id]` | int | By subproject |
| `filter[services_id]` | int | By service |
| `filter[lumpsum_services_id]` | int | By lump sum service |
| `filter[billable]` | int | See table above |
| `filter[text]` / `filter[texts_id]` | string / int | By description text / text ID |
| `filter[teams_id]` | int | By team (**entrygroups only**) |
| `filter[budget_type]` | string | `rep_filter_budget_strict`, `rep_filter_budget_strict_completed`, `rep_filter_budget_strict_incomplete`, `rep_filter_budget_soft`, `rep_filter_budget_soft_completed`, `rep_filter_budget_soft_incomplete`, `rep_filter_budget_without`, `rep_filter_budget_without_strict` |

---

# 1. Entries — `/api/v2/entries`

Entry types: `type=1` time entry, `type=2` lump sum value, `type=3` lump sum service (amount × price).

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v2/entries` | List entries (paginated) |
| GET | `/api/v2/entries/[id]` | Get single entry |
| POST | `/api/v2/entries` | Create entry |
| PUT | `/api/v2/entries/[id]` | Update entry (all body params optional) |
| DELETE | `/api/v2/entries/[id]` | Delete entry → `{"success": true}` |

## GET list — parameters

Required: `time_since`, `time_until` (ISO 8601 UTC; period filter).
Optional: all common filters above, plus:
- `page` (int, ≥1) and `items_per_page` (int, 1–1000)
- `enhanced_list` (bool) — adds names/text/revenue to each entry
- `calc_also_revenues_for_projects_with_hard_budget` (bool)

Response: `{ "paging": { items_per_page, current_page, count_pages, count_items }, "entries": [ entry objects ] }`

## POST create

Schema-required: `customers_id` (int), `billable` (0 or 1). Practically required per type:

| Type | Also needed |
|---|---|
| 1 Time entry | `services_id`, `time_since`, `time_until` (or `duration`) |
| 2 Lump sum value | `services_id`, `lumpsum` (float), `time_since` |
| 3 Lump sum service | `lumpsum_services_id`, `lumpsum_services_amount` (float), `time_since` |

Optional (create/update): `users_id` (int, defaults to API user), `projects_id` (int), `subprojects_id` (int), `text` (string), `duration` (int, seconds), `hourly_rate` (float), `lumpsum` (float), `lumpsum_services_amount` (float); create only: `clocked_offline` (bool), `time_clocked_since` (string). PUT additionally allows `billable` 0/1/2/12.

Response (create/get/update): `{ "entry": { ... } }`

## Entry object — important fields

All types: `id` (int), `type` (int 1/2/3), `customers_id` (int), `projects_id` (int|null), `subprojects_id` (int|null), `users_id` (int), `billable` (int), `texts_id` (int|null), `time_since` (ISO UTC), `time_until` (ISO UTC | null — null while clock running), `time_insert`, `time_last_change`.

Type 1 extras: `services_id`, `duration` (int, **seconds**; null while clock running), `clocked` (bool — created via clock), `clocked_offline` (bool), `time_clocked_since` (string|null), `time_last_change_work_time`, `hourly_rate` (float, needs access rights).

Type 2 extras: `services_id`, `lumpsum` (float).
Type 3 extras: `lumpsum_services_id`, `lumpsum_services_amount` (float), `lumpsum_services_price`.

With `enhanced_list=true`: `customers_name`, `projects_name`, `subprojects_name`, `users_name`, `services_name`, `text`, `revenue` (float, needs access rights).

## Examples

```bash
# List January entries for one user, billable only, with names
curl -X GET \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  "https://my.clockodo.com/api/v2/entries?time_since=2026-01-01T00:00:00Z&time_until=2026-02-01T00:00:00Z&filter[users_id]=123&filter[billable]=1&enhanced_list=true&page=1"

# Create a time entry
curl -X POST \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"customers_id":1234,"services_id":56,"projects_id":789,"billable":1,"time_since":"2026-07-09T08:00:00Z","time_until":"2026-07-09T10:30:00Z","text":"Code review"}' \
  "https://my.clockodo.com/api/v2/entries"
```

---

# 2. Clock — `/api/v2/clock`

Stopwatch for live time tracking. Responses contain time-entry objects (see above) plus `current_time` (ISO UTC).

| Method | Path | Purpose | Response (top level) |
|---|---|---|---|
| GET | `/api/v2/clock` | Get running entry | `{ "running": entry \| null, "stopped": entry \| null, "current_time" }` |
| POST | `/api/v2/clock` | Start the clock | `{ "running": entry, "stopped": entry \| null, "current_time", "stopped_has_been_truncated": bool, "additional_message"? }` |
| PUT | `/api/v2/clock/[entry id]` | Change times/duration of clocked entry | `{ "updated": entry, "running": entry \| null, "overlapping_correction": obj \| null, "current_time" }` |
| DELETE | `/api/v2/clock/[entry id]` | Stop the clock (id = running entry's id) | `{ "stopped": entry, "running": entry \| null, "current_time", "stopped_has_been_truncated": bool }` |

## Parameters

- **GET** — optional: `users_id` (int, query another user's clock).
- **POST (start)** — required: `customers_id` (int), `services_id` (int). Optional: `billable` (int; defaults to customer/project default if omitted), `projects_id` (int), `subprojects_id` (int), `text` (string, ≤1000 chars), `time_since` (ISO UTC), `duration_transfer` (int, seconds), `users_id` (int, start clock for another user).
- **PUT (change)** — body, all optional: `duration` (int, seconds — new duration) with `duration_before` (int, seconds — current duration, **concurrency guard**); and/or `time_since` with `time_since_before` / `time_until_before` (same guard pattern for timestamps).
- **DELETE (stop)** — query, all optional: `users_id` (stop another user's clock), `time_until` (ISO UTC, stop at a specific time), `start_new` (bool), `away` (int).

Starting a new clock while one runs stops the previous one (returned as `stopped`). A running entry has `time_until = null` and `duration = null`. Entries clocked longer than 24 h get truncated (`stopped_has_been_truncated`).

## Examples

```bash
# Start the clock
curl -X POST \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"customers_id":1234,"services_id":56,"billable":1,"text":"Support call"}' \
  "https://my.clockodo.com/api/v2/clock"

# Stop the clock (use id of the running entry from GET /api/v2/clock)
curl -X DELETE \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  "https://my.clockodo.com/api/v2/clock/987654"
```

---

# 3. Favorites — start — `/api/v2/favorites/[id]/start`

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v2/favorites/[id]/start` | Start the clock from a saved favorite (no body) |

Response: same shape as POST `/api/v2/clock` (`running`, `stopped`, `current_time`, `stopped_has_been_truncated`, optional `additional_message`).

```bash
curl -X POST \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  "https://my.clockodo.com/api/v2/favorites/42/start"
```

---

# 4. Entry groups — `/api/v2/entrygroups`

Aggregate, bulk-edit, or bulk-delete entries matching time period + filters. Full docs: https://docs.clockodo.com/#tag/EntryGroup

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v2/entrygroups` | Grouped aggregation (durations/revenues) |
| PUT | `/api/v2/entrygroups` | Bulk-edit matching entries (two-stage confirm; JSON body) |
| DELETE | `/api/v2/entrygroups` | Bulk-delete matching entries (two-stage confirm; query params) |

## GET — parameters

Required: `time_since`, `time_until` (ISO UTC), `grouping` (array, e.g. `grouping[]=projects_id&grouping[]=services_id`).

Grouping options: `customers_id`, `projects_id`, `subprojects_id`, `services_id`, `users_id`, `texts_id`, `lumpsum_services_id`, `billable`, `is_lumpsum`, `year`, `month`, `week`, `day`. Multiple options → nested `sub_groups`.

Optional: all common filters (billable only 0/1/2 here; `filter[teams_id]` supported), plus `round_to_minutes` (int, e.g. 15), `prepend_customer_to_project_name` (bool), `calc_also_revenues_for_projects_with_hard_budget` (bool).

Response: `{ "groups": [ group objects, possibly nested via sub_groups ] }`

## Group object fields

`grouped_by` (string, criterion), `group` (string, identifier), `name` (string), `duration` (int, seconds), `restrictions` (object — other filters applying to this group, e.g. `users_id`, `teams_id`, `billable`, `budget_type`), `sub_groups` (array|null).
With access rights: `revenue`, `hourly_rate` (float|null, average), `hourly_rate_is_equal_and_has_no_lumpsums` (bool — if true, revenue = hourly_rate × duration), `budget_used` (bool), `has_budget_revenues_billed` / `has_budget_revenues_not_billed` (bool), `has_non_budget_revenues_billed` / `has_non_budget_revenues_not_billed` (bool).

## PUT / DELETE — bulk edit/delete with confirm_key (two-stage)

Required: `time_since`, `time_until`. Optional: `filter[...]` (common filters, billable 0/1/2, incl. `teams_id`) to select entries. PUT uses a JSON body; DELETE uses query parameters.

PUT modification params (set new values): `users_id`, `customers_id`, `projects_id`, `subprojects_id`, `services_id`, `lumpsum_services_id`, `billable` (0/1/2), `text`, `hourly_rate`.

Flow: 1) send request **without** `confirm_key` → response `{ "confirm_key": "...", "affected_entries": N }` (nothing changed yet). 2) resend the **same** request plus `confirm_key` → `{ "success": true, "edited_entries": N }`.

## Examples

```bash
# Aggregate durations per project, then service, for June 2026
curl -X GET \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  "https://my.clockodo.com/api/v2/entrygroups?time_since=2026-06-01T00:00:00Z&time_until=2026-07-01T00:00:00Z&grouping[]=projects_id&grouping[]=services_id&filter[customers_id]=456"

# Bulk-move a customer's June entries to another project (stage 1, get confirm_key)
curl -X PUT \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"time_since":"2026-06-01T00:00:00Z","time_until":"2026-07-01T00:00:00Z","filter":{"customers_id":456},"projects_id":999}' \
  "https://my.clockodo.com/api/v2/entrygroups"
# → returns {"confirm_key":"...","affected_entries":N}; repeat same body + "confirm_key":"..." to execute
```

---

# 5. Entry texts — `/api/v3/entriesTexts` (note: **v3**)

Read-only search over descriptions of time and lump sum entries. Full docs: https://docs.clockodo.com/#tag/EntryText

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v3/entriesTexts` | Search entry description texts |

## Parameters

Required: `mode` (string): `add`, `edit`, or `reports` (context the suggestions are for).

Optional:
- `term` (string, ≤1000 chars) — text to search for
- `items` (int, 1–800) — number of items to return
- Filters (**different from entries!**): `filter[time_since]`, `filter[time_until]`, `filter[day]` (all plain dates `YYYY-MM-DD`), `filter[users_id]`, `filter[projects_id]`, `filter[services_id]` (each: single int, array, or CSV string), `filter[customers_id]` (int), `filter[billable]` (0/1/2/12)

## Response

```json
{
  "data": [
    { "id": 10, "label": "Weekly meeting", "value": "Weekly meeting" }
  ]
}
```

`id` values are `texts_id`s usable in `filter[texts_id]` on entries/entrygroups.

## Example

```bash
# Find description texts matching "meeting" among 2026 entries
curl -X GET \
  -H 'X-ClockodoApiUser: user@example.com' \
  -H 'X-ClockodoApiKey: KEY' \
  -H 'X-Clockodo-External-Application: MyApp;user@example.com' \
  "https://my.clockodo.com/api/v3/entriesTexts?mode=reports&term=meeting&filter[time_since]=2026-01-01&filter[time_until]=2026-12-31"
```
