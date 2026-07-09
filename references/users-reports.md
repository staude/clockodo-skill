# Clockodo API Reference: Users, Teams, User Reports, Aggregates, Webhooks

Condensed reference compiled 2026-07-09 from https://docs.clockodo.com (OpenAPI spec) and www.clockodo.com/en/api/*.
Legacy unversioned endpoints (e.g. `/api/users`, `/api/teams`) were decommissioned in May 2026 — always use the versioned paths below.

## General

- **Base URL:** `https://my.clockodo.com/api/[resource]` (versioned: `https://my.clockodo.com/api/v3/users` etc.)
- **Auth (HTTP Basic):** user = account email, password = personal API key
  (alternative headers: `X-ClockodoApiUser: <email>` + `X-ClockodoApiKey: <key>`)
- **Mandatory client identification header on every request:**
  `X-Clockodo-External-Application: [app or company name];[tech contact email]`
- **Localization:** `Accept-Language: en|de|fr`
- **Errors:** standard HTTP codes; 400 bad request, 401 auth, 403 rights, 404, 409 conflict, 422 validation (body: `{"errors":[...]}`), 429 rate limit
- **Rate limits per user:** 900/min, 2250/15min, 4500/h, 20000/day. Same quota across all versions of an endpoint. Back off with exponential retry on 429.
- **Paging (v3+ list endpoints):** query `page` (>=1), `items_per_page` (1–1000); response contains `paging: {items_per_page, current_page, count_pages, count_items}`.
- **Response wrappers:** v3/v4 endpoints wrap results in `data` (list: `{"paging":{...},"data":[...]}`, single: `{"data":{...}}`). Older v2 endpoints use named keys (`{"users":[...]}`, `{"user":{...}}`). DELETE returns `{"success": true}`.

Common enums used below:

| Enum | Values |
|---|---|
| `role` | `worker` (Worker), `owner` (Administrator) — only two roles |
| `language` | `en`, `fr`, `de` |
| `wage_type` | `1` = salary, `2` = hourly wage (DATEV export) |
| `edit_lock_dyn` (days) | 1, 2, 3, 5, 8, 15, 31, 46, 91 |
| `work_time_edit_lock_days` | 0, 1, 2, 3, 5, 8, 15, 31, 46, 91 |
| `scope` (UserScope) | `manageAbsences`, `viewAbsences`, `viewUserReports`, `viewUserReportsDetailed`, `viewPresences` |

---

## 1. Users (co-workers) — current: `/api/v3/users`

`/api/v2/users` still exists (wrapper keys `users`/`user`); **v3 is current** (wrapper `data`, adds paging/filter/sort, `dry_run`/`force` on delete).

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v3/users` | List co-workers (paged) |
| GET | `/api/v3/users/{id}` | Single co-worker |
| POST | `/api/v3/users` | Create co-worker |
| PUT | `/api/v3/users/{id}` | Update co-worker |
| DELETE | `/api/v3/users/{id}` | Delete co-worker (`?dry_run=true` to preview, `?force=true` to force) |
| GET | `/api/v4/users/me` | Current authenticated user (see section 5) |

### GET list query parameters (all optional)

| Param | Type | Meaning |
|---|---|---|
| `filter[active]` | bool | Only (in)active users |
| `filter[fulltext]` | string | Fulltext search |
| `filter[teams_id]` | int / int[] / csv (0 or null = no team) | Filter by team |
| `page`, `items_per_page` | int | Paging (items 1–1000) |
| `scope` | UserScope enum | Restrict to users visible under a specific right |
| `sort` | enum, `-` prefix = desc | `active`, `id`, `name`, `number`, `role`, `teams_name` |

### POST (create) body — required: `name` (str ≤100), `email` (str ≤90), `role` (`worker`|`owner`)

Optional: `active` (bool), `number` (str|null ≤50, personnel no.), `language`, `timezone` (e.g. `Europe/Berlin`), `timeformat_12h` (bool), `weekstart_monday` (bool), `wage_type` (1|2), `teams_id` (int|null), `boss` (int|null, supervisor user id), `mail_to_user` (bool, send invite mail, default false), `start_date` (date `YYYY-MM-DD`), `show_favorites` (bool), `budget_notifications` (bool), `default_holidays_count` / `default_target_hours` / `default_work_time_regulation` (bool, use company defaults), `work_time_regulations_id` (int|null), `exempt_from_flextime` (bool), `absence_managers_id` (int[], ≤500), `access_groups_ids` (int[], ≤30), `bill_service_id` (str|null), and admin-only edit locks: `edit_lock` (date|null), `edit_lock_dyn` (enum|null), `edit_lock_sync` (bool), `work_time_edit_lock_days` (enum|null).

PUT accepts the same fields (all optional). Gotchas: `timezone` can only be changed for the company creator during trial phase; `can_generally_see_absences`, `can_generally_manage_absences`, `can_add_customers` are only editable for role `worker`; edit-lock fields need admin or elevated access `manage_users_access`.

### User object (UserV3) response fields

Always present: `id`, `name`, `weekstart_monday`, `weekend_friday` (deprecated, no effect), `active`, `timeformat_12h`, `language`, `timezone`, `teams_id` (int|null), `initials`, `nonbusiness_groups_id` (int|null, **deprecated** — use `/api/v2/usersNonbusinessGroups`).

Also: `email`, `role`, `number`, `boss` (int|null), `absence_managers_id` (int[]), `access_groups_ids` (int[]), `can_generally_see_absences`, `can_generally_manage_absences`, `can_add_customers` (bool), `work_time_regulations_id` (int|null; `0` = none, `null` = company default), `default_work_time_regulation`, `default_holidays_count`, `default_target_hours` (bool), `wage_type` (1|2|null), `edit_lock` (date|null), `edit_lock_dyn`, `edit_lock_sync`, `work_time_edit_lock_days`, `budget_notifications`, `future_coworker` (bool, cannot log in yet; license free until start), `start_date`, `exit_date` (date|null, auto-archives user), `exempt_from_flextime`, `creator` (int|null), `created_at` (ISO datetime), `bill_service_id` (admin only), `support_pin`.
Deprecated duplicates you may see: `worktime_regulation_id` → use `work_time_regulations_id`; `nonbusinessgroups_id` → `nonbusiness_groups_id`.

### Examples

```bash
# List active users, sorted by name
curl -u "$EMAIL:$APIKEY" \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v3/users?filter[active]=true&sort=name&items_per_page=100'

# Create a worker
curl -u "$EMAIL:$APIKEY" \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"name":"Jane Doe","email":"jane@example.com","role":"worker","teams_id":5,"mail_to_user":true}' \
  'https://my.clockodo.com/api/v3/users'
```

---

## 2. User access rights (read-only) — `/api/v2/users/{users_id}/access/...`

Query which customers/projects/services a co-worker may use. **GET only — editing via API is not possible.**

| Method | Path | Returns |
|---|---|---|
| GET | `/api/v2/users/{users_id}/access/customers-projects` | `{"add": ..., "report": ..., "edit": ...}` |
| GET | `/api/v2/users/{users_id}/access/services` | `{"add": ...}` |

Each right value is either:
- `true` / `false` — right applies to ALL (or none) customers+projects / services, or
- a rights object for selective access:

```json
// customers-projects: keys are customer IDs
{ "add": { "17": true, "23": { "projects": { "101": true, "102": true } } },
  "report": false,
  "edit": true }
// services: keys are service IDs
{ "add": { "3": true, "9": true } }
```

`"<customers_id>": true` = whole customer incl. all projects; a nested `projects` map = only the listed project IDs.

```bash
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v2/users/42/access/customers-projects'
```

---

## 3. Teams — current: `/api/v3/teams`

`/api/v2/teams` still exists (object `{id, name, leader}`, wrappers `teams`/`team`); **v3 is current** — adds `user_ids`, paging, filter, sort; wrapper `data`.

| Method | Path | Body / params |
|---|---|---|
| GET | `/api/v3/teams` | Optional: `filter[fulltext]` (str), `page`, `items_per_page` (1–1000), `scope` (UserScope), `sort` (`id`, `-id`, `name`, `-name`) |
| GET | `/api/v3/teams/{id}` | — |
| POST | `/api/v3/teams` | Required: `name` (str ≤100). Optional: `leader` (int|null, user id of team leader), `user_ids` (int[] ≤500, or single int, or csv string) — members to assign |
| PUT | `/api/v3/teams/{id}` | Optional: `name`, `leader`, `user_ids` |
| DELETE | `/api/v3/teams/{id}` | Returns `{"success": true}` |

Team object (TeamV3): `id` (int), `name` (str), `leader` (int|null), `user_ids` (int[]).
Gotcha: assigning a user who already belongs to another team yields a 400 `UserHasAnotherTeam` error with `details.users_in_another_team: [ids]` (a user has at most one team; `teams_id` on the user).

```bash
# Create a team with members
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"name":"Support","leader":42,"user_ids":[42,43,44]}' \
  'https://my.clockodo.com/api/v3/teams'

# List teams
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v3/teams?sort=name'
```

---

## 4. User reports (year sums, holidays, overtime) — `/api/userreports` (v1, still current)

No v2/v3 variant exists; this v1 path is NOT deprecated in the current spec. Requires the user-reports module; detailed data needs `viewUserReports`/`viewUserReportsDetailed` rights (admins see all).

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/userreports?year=YYYY[&type=N]` | Reports for ALL co-workers → `{"userreports":[UserReport, ...]}` |
| GET | `/api/userreports/{users_id}?year=YYYY[&type=N]` | One co-worker → `{"userreport": UserReport}` |

Parameters: `year` (int, **required**, 1910–2027), `type` (int, optional, default 0).

### `type` levels — what each includes

| type | Granularity | Adds |
|---|---|---|
| 0 | Year only (default) | Annual sums only (no `month_details`) |
| 1 | + months | `month_details[]` |
| 2 | + weeks | `week_details[]` inside months |
| 3 | + days | `day_details[]` inside weeks |
| 4 | + work times | Day data additionally includes `work_start`, `work_end`, `breaks[]` |

### UserReport object (top level; all time sums in **seconds** (float), holiday/absence values in **days**)

| Field | Type | Meaning |
|---|---|---|
| `users_id` | int | User ID |
| `users_name` / `users_email` | string | Name / email |
| `users_number` | string\|null | Personnel number |
| `sum_target` | float\|null | Planned (target) work time for the year, seconds |
| `sum_hours` | float | Actual worked time in the year, seconds |
| `sum_reduction_used` | float | Overtime reductions taken in the year, seconds |
| `sum_reduction_planned` | float | Planned overtime reductions in the rest of the year, seconds |
| `overtime_carryover` | float | Overtime carried over into the year, seconds |
| `overtime_reduced` | float | Overtime paid out / reduced in the year, seconds |
| `diff` | float | Time-account difference for the year, seconds (worked − target, incl. carryover logic) |
| `holidays_quota` | float | Vacation days quota for the year |
| `holidays_carry` | float | Vacation days carried over from previous year |
| `sum_absence` | object | Absence day counts, see below |
| `surcharges` | object | Surcharge seconds: `saturday`, `sunday`, `nonbusiness`, `nonbusiness_special`, `night`, `night_increased` |
| `workdays` | float | Number of workdays |
| `month_details` | array\|null | Only with `type>=1` |

`sum_absence` keys (all float, in days): `regular_holidays` (vacation used), `sick_self`, `sick_child`, `special_leaves`, `school`, `maternity_protection`, `home_office`, `out_of_office`, `quarantine`, `military_service`.
Remaining vacation = `holidays_quota + holidays_carry - sum_absence.regular_holidays`.

### Nested detail objects

`month_details[]` (type>=1): `nr` (1–12), `sum_target` (float|null), `sum_hours`, `sum_hours_without_compensation`, `sum_reduction_used` (float|null), `sum_overtime_reduced`, `diff`, `surcharges`, `week_details` (array|null).

`week_details[]` (type>=2): `nr` (ISO 8601 week no.), `sum_target` (float|null), `sum_hours`, `sum_reduction_used` (float|null), `diff`, `surcharges`, `day_details` (array|null).

`day_details[]` (type>=3): `date` (`YYYY-MM-DD`), `weekday` (int), `nonbusiness` (bool, public holiday), `count_absence` (same keys as `sum_absence`; values 0 / 0.5 / 1 per day), `count_reduction_used` (float|null), `target` (float|null, effective target seconds), `target_raw` (float|null, target before absence compensation), `hours` (float|null), `hours_without_compensation` (float|null), `diff` (float), `surcharges`. Values may be null for future days.
Only with `type=4`: `work_start` (datetime|null), `work_end` (datetime|null), `breaks[]` of `{since: datetime, until: datetime, length: float seconds}`.

```bash
# Full-year overview for user 42 incl. days and work times
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/userreports/42?year=2026&type=4'

# Yearly sums for all co-workers
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/userreports?year=2026'
```

---

## 5. Current user: `/api/v2/aggregates/users/me` (DEPRECATED) → `/api/v4/users/me`

**`GET /api/v2/aggregates/users/me` is marked deprecated** in the current spec but still works (read-only). Successor for the user object is **`GET /api/v4/users/me`**, which returns `{"data": <UserV3>}` (fields as in section 1) — note it returns only the user, not company/worktime data.

### v2 aggregates response structure

```json
{ "user": { ...UserV1... }, "company": { ...CompanyV1... }, "worktime_regulation": { ... } | null }
```

- `user`: like the user object in section 1 (v1 shape; incl. `id`, `name`, `email`, `role`, `active`, `language`, `timezone`, `teams_id`, edit locks, ...).
- `company` (CompanyV1):

| Field | Type | Meaning |
|---|---|---|
| `id`, `name` | int, str | Company |
| `timezone_default` | str | Default timezone |
| `currency` | str\|null | Currency code |
| `allow_entries_text_multiline` | bool | Multi-line entry descriptions |
| `allow_entries_for_customers` | bool | Entries directly on customers (without project) |
| `allow_entry_overlaps` | bool | Overlapping entries allowed |
| `force_linked_entry_times` | bool | Duration must equal until−since |
| `default_customers_id`, `default_services_id` | int\|null | Defaults for new entries |
| `module_absence`, `module_work_time`, `module_user_reports`, `module_project_times`, `module_entries_texts` | bool | Enabled modules (`module_targethours`/`module_target_hours`/`module_userreports` are legacy aliases) |
| `nonbusiness_group_default` | int\|null | Default public-holiday group |
| `worktime_regulation_default` | int\|null | Default work time regulation id |
| `worktime_evaluate_regulations_since` | str\|null | Date since when break rules are evaluated |
| `worktime_force_breaks` | int | Break enforcement: 0 = off, 1/2 = auto-subtract modes |
| `holidays_count_default` | float | Default vacation days |
| `absence_reduces_target_hours` | bool | Absences reduce target hours |
| `compensate_day_default`, `compensate_month_default` | float | Default compensation values |
| `target_hours_default` | object | Default target hours per weekday (float per day) |
| `onboarding_complete` | bool | Registration finished |

- `worktime_regulation` (or null): `id` (int), `daily_max` (float|null, hours), `weekly_max` (float|null), `interval_max` (float|null), `add_to_worktime` (bool, mandatory breaks count as work time), `rules[]`: `{id: int, worktime: float (daily hours threshold), break_sum: int (required break, minutes), splitting: object|null (map of minimum break-part lengths, minutes)}`.

```bash
# Preferred: current user object
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v4/users/me'

# Deprecated but returns user + company + worktime_regulation in one call
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v2/aggregates/users/me'
```

---

## 6. Webhooks

**Webhook management is not in the official OpenAPI spec** — subscriptions are normally created/edited in the Clockodo UI (menu: Webhooks): choose event, target URL, and a token. Clockodo then POSTs event notifications to your URL. (An undocumented `GET /api/v2/webhooks` exists and returns `{"data": [...]}` with the configured subscriptions — useful read-only, but it may change without notice.)

### Validation
On create or URL change, Clockodo POSTs `{"secret": "XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX"}` to your URL; you must enter that secret in the Clockodo UI to activate the webhook.

### Delivery payload (HTTP POST, JSON)

```json
{
  "subscription_id": 42,
  "company_id": 1337,
  "occurred_at": "2026-07-09T17:02:00Z",
  "event_name": "team.updated",
  "payload": { "team": { "id": 9001 } },
  "token": "My_Sup3r_T0k3n"
}
```

**Only the entity ID is transmitted — never full datasets or deltas.** Fetch the current entity via the API after receiving an event. Verify `token` on every delivery; design your handler idempotent (duplicates possible); log deliveries.

### Event names (complete enum)

| Entity (payload key) | Events |
|---|---|
| `user` | `user.created`, `user.updated`, `user.deleted` |
| `team` | `team.created`, `team.updated`, `team.deleted` |
| `absence` | `absence.created`, `absence.updated`, `absence.deleted`, `absence.approved` |
| `customer` | `customer.created`, `customer.updated`, `customer.deleted` |
| `project` | `project.created`, `project.updated`, `project.deleted`, `project.completed`, `project.budget_notification` |
| `subproject` | `subproject.created`, `subproject.updated`, `subproject.deleted` |
| `service` | `service.created`, `service.updated`, `service.deleted` |
| `lump_sum_service` | `lump_sum_service.created`, `.updated`, `.deleted` |
| `entry` | `entry.created`, `entry.updated`, `entry.deleted`, `entry.started`, `entry.stopped` |
| `holidays_quota` | `holidays_quota.created`, `.updated`, `.deleted` |
| `holidays_carry` | `holidays_carry.created`, `.updated`, `.deleted` |
| `overtime_carry` | `overtime_carry.created`, `.updated`, `.deleted` |
| `nonbusiness_group` | `nonbusiness_group.created`, `.updated`, `.deleted` |
| `work_time_change_request` | `work_time_change_request.created`, `.updated`, `.deleted` |

Example receiver flow for `user.updated`:

```bash
# 1. Webhook arrives: {"event_name":"user.updated","payload":{"user":{"id":42}}, "token":"..."}
# 2. Verify token, then fetch current state:
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v3/users/42'
```

---

## Version cheat sheet (as of 2026-07)

| Resource | Current | Older/deprecated |
|---|---|---|
| Users | `/api/v3/users` | `/api/v2/users` (older wrapper style); unversioned `/api/users` decommissioned |
| Current user | `/api/v4/users/me` | `/api/v2/aggregates/users/me` (deprecated, but only source of company + worktime_regulation aggregate) |
| Access rights | `/api/v2/users/{id}/access/customers-projects`, `.../access/services` (GET only) | — |
| Teams | `/api/v3/teams` | `/api/v2/teams` |
| User reports | `/api/userreports` (v1, no successor, not deprecated) | — |
| Webhooks | UI-managed; POST deliveries to your URL | — |
