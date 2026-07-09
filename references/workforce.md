# Clockodo API Reference: Workforce / Absence Resources

Source: docs.clockodo.com OpenAPI spec (version 2026-07-08) + legacy pages on clockodo.com/en/api/.

## Basics (apply to all endpoints below)

- **Base URL:** `https://my.clockodo.com/api` (paths below are relative, e.g. `GET /v4/absences` = `GET https://my.clockodo.com/api/v4/absences`)
- **Auth (choose one):**
  - HTTP Basic: user = account email, password = personal API key (`-u email:apikey`)
  - Headers: `X-ClockodoApiUser: <email>` + `X-ClockodoApiKey: <api key>`
- **Mandatory client identification header on every request:**
  `X-Clockodo-External-Application: <app or company name>;<technical contact email>`
- **Localization:** `Accept-Language: en|de|fr`
- **Errors:** standard HTTP codes (400 bad request, 401 auth, 403 rights, 404, 409 conflict/duplicate, 422 validation, 429 rate limit). Error bodies: `{"errors":[{"type","message","details","path"}]}`.
- **Rate limits (per user):** 900/min, 2250/15min, 4500/h, 20000/day. Version switches do NOT grant separate quota. Back off on 429.
- **Pagination (where supported):** `page`, `items_per_page` (max 100); response contains `paging: {items_per_page, current_page, count_pages, count_items}`.
- **`filter` query params** use deepObject style: `filter[users_id]=123`, `filter[year]=2026`. Where a filter key accepts multiple values, pass an array (`filter[status][]=0&filter[status][]=1`) or CSV string (`filter[status]=0,1`).

### IMPORTANT: Legacy decommissioning (May 1, 2026 — already in effect)

Clockodo decommissioned older unversioned endpoints on **2026-05-01**. **Do not call** `/api/absences`, `/api/holidaysquota`, `/api/holidayscarry`, `/api/overtimecarry`, `/api/nonbusinessdays`, `/api/nonbusinessgroups` anymore. Current versions:

| Resource | CURRENT endpoint | Legacy (dead) |
|---|---|---|
| Absences | `/v4/absences` | `/absences` |
| Holiday quota | `/v2/holidaysQuota` | `/holidaysquota` |
| Holiday carryover | `/v3/holidaysCarry` | `/holidayscarry` (keyed by users_id+year) |
| Overtime carryover | `/v3/overtimeCarry` | `/overtimecarry` (keyed by users_id+year) |
| Overtime reductions | `/v3/overtimeReductions` | (new resource, no legacy) |
| Target hours | `/targethours` | — still unversioned AND still current in the spec |
| Nonbusiness days | `/v2/nonbusinessDays` (full CRUD) | `/nonbusinessdays` (was read-only) |
| Nonbusiness groups | `/v2/nonbusinessGroups` (full CRUD) | `/nonbusinessgroups` (was read-only) |
| User↔nonbusiness days (resolved) | `/v2/usersNonbusinessDays` | — |
| User↔nonbusiness group assignment | `/v3/usersNonbusinessGroups` | — |
| Work times | `/v2/workTimes` (read-only) | — |
| Work time change requests | `/v2/workTimes/changeRequests` (+ **approve via `/v3/.../approve`**) | v2 `approve`/`decline` sub-endpoints are flagged deprecated |

Endpoint paths are camelCase in current versions (`holidaysQuota`, `workTimes`) — casing matters.

---

## 1. Absences — `/v4/absences`

Vacations, sick days, overtime reduction etc. Two shapes: **day absences** (all types except 3, quantified in `count_days`) and **hour absences** (only type 3 = overtime reduction, quantified in `count_hours`).

| Method & Path | Purpose |
|---|---|
| `GET /v4/absences` | List (filterable) |
| `GET /v4/absences/{id}` | Single absence |
| `POST /v4/absences` | Create |
| `PUT /v4/absences/{id}` | Update |
| `DELETE /v4/absences/{id}` | Delete → `{"success": true}`. Requires absence-admin rights; only for already cancelled/declined absences |

**GET list parameters (all optional):**

| Param | Type | Meaning |
|---|---|---|
| `filter[year]` | int (2000–2037), multi | Restrict to year(s) |
| `filter[users_id]` | int, multi | Restrict to user(s) |
| `filter[teams_id]` | int/null, multi | Restrict to team(s) |
| `filter[status]` | int (see status enum), multi | Restrict to status(es) |
| `filter[type]` | int (see type enum), multi | Restrict to type(s) |
| `filter[users_active]` | bool | Only (in)active users |
| `scope` | `manageableAbsences` \| `viewableAbsences` | Which absences relative to caller's rights |

**POST body** (JSON): required `date_since` (YYYY-MM-DD), `type` (int enum). Optional: `date_until` (string|null), `half_day` (bool), `count_hours` (number|null, for type 3), `users_id` (int, defaults to caller), `status` (0–4; on create only 0/1 make sense), `sick_note` (bool, types 4/5 only), `note` (string|null, private), `public_note` (string|null), `allow_override` (int[] — IDs of existing absences that may be shortened/deleted to resolve conflicts; a 409/422 collision error returns `colliding_absences: [ids]`).

**PUT body**: same fields as POST minus `users_id` (all optional).

**Response object** (wrapped in `data`; list returns `data: []` array):
`id`, `users_id`, `date_since`, `date_until`, `type`, `status`, `count_days` (number; day absences), `count_hours` (number|null; only for type 3 hour absences), `note` (admin/own only), `public_note`, `sick_note` (bool|null; admin/own, types 4/5 only), `date_enquired`, `date_approved`, `approved_by` (all three admin/own only, string|null / int|null).

**Absence `type` enum:**

| Value | Name | Meaning |
|---|---|---|
| 1 | RegularHoliday | Holiday from the quota (counts against holiday quota) |
| 2 | SpecialLeave | Special leave (paid) |
| 3 | OverTimeReduction | Reduction of overtime — the only hour-based type (`count_hours`) |
| 4 | SickSelf | Sick day |
| 5 | SickChild | Sick day of a child |
| 6 | School | School / further education |
| 7 | MaternityProtection | Maternity protection |
| 8 | HomeOffice | Home office (planned hours get applied) |
| 9 | OutOfOffice | Work out of office (planned hours get applied) |
| 10 | SpecialLeaveUnpaid | Special leave (unpaid) |
| 11 | SickSelfUnpaid | Sick day (unpaid) |
| 12 | SickChildUnpaid | Sick day of a child (unpaid) |
| 13 | Quarantine | Quarantine (work not possible) |
| 14 | MilitaryService | Military / alternative service |
| 15 | SickSelfWithCertificate | Sick day (sickness benefit) |

**Absence `status` enum:** `0` Enquired/requested · `1` Approved · `2` Declined · `3` ApprovalCancelled · `4` Cancelled (request withdrawn).

```bash
# List all approved holidays of user 12345 in 2026
curl -u "$EMAIL:$APIKEY" \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v4/absences?filter[year]=2026&filter[users_id]=12345&filter[status]=1&filter[type]=1'

# Create an approved vacation (type 1) for user 12345
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"users_id":12345,"date_since":"2026-08-03","date_until":"2026-08-07","type":1,"status":1,"note":"Summer vacation"}' \
  'https://my.clockodo.com/api/v4/absences'
```

---

## 2. Holiday quota — `/v2/holidaysQuota`

Annual vacation-day entitlement per user, defined for a year range.

| Method & Path | Purpose |
|---|---|
| `GET /v2/holidaysQuota` | List; optional `users_id`, `year`, `filter[users_id]`, `filter[year]` |
| `GET /v2/holidaysQuota/{id}` | Single |
| `POST /v2/holidaysQuota` | Create |
| `PUT /v2/holidaysQuota/{id}` | Update (fields optional) |
| `DELETE /v2/holidaysQuota/{id}` | Delete → `{"success": true}` |

**Object / POST body** (response wrapped in `data`):

| Field | Type | Req (POST) | Meaning |
|---|---|---|---|
| `id` | int | — | Quota row ID (response only) |
| `users_id` | int | yes | Employee |
| `year_since` | int (YYYY) | yes | First year the quota applies |
| `year_until` | int\|null (YYYY) | no | Last year (null = open-ended) |
| `count` | number | yes | Vacation days per year (full/half values only) |
| `note` | string\|null | no | Note (new in v2 vs legacy) |

```bash
# 30 days/year for user 12345 from 2026, open-ended
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"users_id":12345,"year_since":2026,"count":30}' \
  'https://my.clockodo.com/api/v2/holidaysQuota'

# List quotas of one user
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v2/holidaysQuota?users_id=12345'
```

---

## 3. Holiday carryover — `/v3/holidaysCarry`

Vacation days carried over INTO a given year from the previous year (per user, per year). **v3 rows have their own `id`** — unlike the dead legacy API which addressed rows by `/[USERS_ID]/[YEAR]`.

| Method & Path | Purpose |
|---|---|
| `GET /v3/holidaysCarry` | List; optional query `users_id` (int), `year` (int) |
| `GET /v3/holidaysCarry/{id}` | Single |
| `POST /v3/holidaysCarry` | Create; required `users_id` (int), `year` (int YYYY, year the carryover applies TO), `count` (number, full/half only); optional `note` (string\|null) |
| `PUT /v3/holidaysCarry/{id}` | Update; optional `year`, `count`, `note` |
| `DELETE /v3/holidaysCarry/{id}` | Delete → `{"success": true}` |

Response object (in `data`): `id`, `users_id`, `year`, `count`, `note`.

```bash
# Carry 4.5 remaining days into 2026 for user 12345
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"users_id":12345,"year":2026,"count":4.5,"note":"Rest from 2025"}' \
  'https://my.clockodo.com/api/v3/holidaysCarry'
```

---

## 4. Overtime carryover — `/v3/overtimeCarry`

Overtime hours carried INTO a year (per user, per year). Same shape as holidaysCarry but with `hours` instead of `count`. v3 rows have their own `id` (legacy used `/[USERS_ID]/[YEAR]`).

| Method & Path | Purpose |
|---|---|
| `GET /v3/overtimeCarry` | List; optional `users_id`, `year` |
| `GET /v3/overtimeCarry/{id}` | Single |
| `POST /v3/overtimeCarry` | Create; required `users_id`, `year` (YYYY), `hours` (number, may be negative); optional `note` |
| `PUT /v3/overtimeCarry/{id}` | Update; optional `year`, `hours`, `note` |
| `DELETE /v3/overtimeCarry/{id}` | Delete → `{"success": true}` |

Response object (in `data`): `id`, `users_id`, `year`, `hours`, `note`.

```bash
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"users_id":12345,"year":2026,"hours":12.25}' \
  'https://my.clockodo.com/api/v3/overtimeCarry'
```

---

## 5. Overtime reductions — `/v3/overtimeReductions`

Manual overtime deductions (e.g. paid out overtime) booked on a specific date. Distinct from absence type 3 (which reduces overtime via an absence).

| Method & Path | Purpose |
|---|---|
| `GET /v3/overtimeReductions` | List; optional `users_id` (multi allowed) |
| `GET /v3/overtimeReductions/{id}` | Single |
| `POST /v3/overtimeReductions` | Create; required `users_id` (int), `date` (YYYY-MM-DD), `hours` (number); optional `note` (string\|null) |
| `PUT /v3/overtimeReductions/{id}` | Update; optional `date`, `hours`, `note` |
| `DELETE /v3/overtimeReductions/{id}` | Delete → `{"success": true}` |

Response object (in `data`): `id`, `users_id`, `date`, `hours`, `note`, `added_at` (ISO 8601), `added_by_users_id`.

```bash
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"users_id":12345,"date":"2026-07-01","hours":8,"note":"Overtime paid out"}' \
  'https://my.clockodo.com/api/v3/overtimeReductions'
```

---

## 6. Target hours — `/targethours` (still unversioned; current)

Planned/contract hours per user, valid for a date range. A row is either `weekly` (per-weekday hours) or `monthly` (monthly total + workday flags). Response is `{"targethours": [...]}` (list) or `{"targethoursRow": {...}}` (single/create/update).

| Method & Path | Purpose |
|---|---|
| `GET /targethours` | List; optional `users_id` |
| `GET /targethours/{id}` | Single |
| `POST /targethours` | Create |
| `PUT /targethours/{id}` | Update |
| `DELETE /targethours/{id}` | Delete → `{"success": true}` |

**Common fields:** `id` (int), `users_id` (int), `type` (`weekly`|`monthly`), `date_since` / `date_until` (YYYY-MM-DD, until nullable), `surcharge_models_id` (int|null), `compensation_monthly` (number — response in **hours**, request body in **minutes** per spec), `test_data` (bool, response only).

**Weekly-only:** `monday`…`sunday` (number, target hours per weekday), `compensation_daily` (response: minutes/day; request: int minutes), `absence_fixed_credit` (bool, response) — true: credited absence hours count against the weekly average; false: they match the specific day's target. On POST/PUT the corresponding write field is `holiday_fixed_credit` (int 0|1).

**Monthly-only:** `monthly_target` (number, hours/month), `workday_monday`…`workday_sunday` (bool).

**POST required:** `users_id`, `type`, `date_since`, `compensation_monthly`, plus for weekly: `monday`…`sunday` (+ `compensation_daily`); for monthly: `monthly_target`, `workday_*`. `PUT` requires `type` and `date_since`.

Note: changing target hours mid-employment is done by ending one row (`date_until`) and creating a new row with a later `date_since`; ranges must not overlap per user (409 on conflict).

```bash
# 8h Mon-Fri from 2026-01-01 for user 12345
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"users_id":12345,"type":"weekly","date_since":"2026-01-01","date_until":null,
       "monday":8,"tuesday":8,"wednesday":8,"thursday":8,"friday":8,"saturday":0,"sunday":0,
       "compensation_daily":0,"compensation_monthly":0}' \
  'https://my.clockodo.com/api/targethours'

curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/targethours?users_id=12345'
```

---

## 7. Nonbusiness days — `/v2/nonbusinessDays` (now full CRUD)

Public holidays / non-working days, each belonging to a nonbusiness group. Legacy API was read-only and returned resolved dates; v2 manages the **definitions**.

| Method & Path | Purpose |
|---|---|
| `GET /v2/nonbusinessDays` | List; optional `nonbusiness_group_id` (int, multi/CSV), `year` (int — evaluation year for `evaluated_date`, default current year) |
| `GET /v2/nonbusinessDays/{id}` | Single; optional `year` |
| `POST /v2/nonbusinessDays` | Create |
| `PUT /v2/nonbusinessDays/{id}` | Update |
| `DELETE /v2/nonbusinessDays/{id}` | Delete → `{"success": true}` |

**Object fields** (in `data`): `id`, `nonbusiness_group_id`, `type`, `name`, `half_day` (bool), `surcharge_special` (bool — counts for special surcharges), `special_id` (int, only type SPECIAL — references a well-known movable holiday, e.g. Easter-based), `day`/`month` (int, only DISTINCT_ONCE and DISTINCT_RECURRING), `year` (int, only DISTINCT_ONCE), `evaluated_date` (string, response only — concrete date resolved for the queried year).

**`type` enum:** `SPECIAL` (predefined movable holiday via `special_id`) · `DISTINCT_ONCE` (fixed day/month/year, occurs once) · `DISTINCT_RECURRING` (fixed day/month, every year).

**POST required:** `nonbusiness_group_id`, `type`, `name`; plus `special_id` (SPECIAL) or `day`+`month` (+`year` for DISTINCT_ONCE). Optional `half_day`, `surcharge_special`.

```bash
# Recurring company holiday on Dec 24 (half day) in group 1
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"nonbusiness_group_id":1,"type":"DISTINCT_RECURRING","name":"Christmas Eve","day":24,"month":12,"half_day":true}' \
  'https://my.clockodo.com/api/v2/nonbusinessDays'

curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v2/nonbusinessDays?year=2026&nonbusiness_group_id=1'
```

---

## 8. Nonbusiness groups — `/v2/nonbusinessGroups` (now full CRUD)

Holiday calendars (e.g. per region). Users are assigned to a group via usersNonbusinessGroups (below).

| Method & Path | Purpose |
|---|---|
| `GET /v2/nonbusinessGroups` | List |
| `GET /v2/nonbusinessGroups/{id}` | Single |
| `POST /v2/nonbusinessGroups` | Create; required `name`; optional `preset` (pre-fills holidays) |
| `PUT /v2/nonbusinessGroups/{id}` | Update; optional `name` |
| `DELETE /v2/nonbusinessGroups/{id}` | Delete → `{"success": true}` |

**Object fields** (in `data`): `id`, `name`, `company_default` (bool).

**`preset` enum (POST):** `germany_by_bw`, `germany_be`, `germany_bb`, `germany_hb-hh-ni-sh`, `germany_he`, `germany_mv`, `germany_nw-rp`, `germany_sl`, `germany_sn`, `germany_st`, `germany_th`, `austria_b`, `austria_k`, `austria_n_w`, `austria_o`, `austria_s`, `austria_st_t_v`, `switzerland`, `australia`, `belgium`, `denmark`, `france`, `gb`, `italy`, `canada`, `netherlands`, `norway`, `poland`, `portugal`, `russia`, `sweden`, `spain`, `czech`, `usa`.

```bash
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"name":"NRW Holidays","preset":"germany_nw-rp"}' \
  'https://my.clockodo.com/api/v2/nonbusinessGroups'
```

---

## 9. User nonbusiness days (resolved per user) — `GET /v2/usersNonbusinessDays`

Read-only: which nonbusiness days actually apply to which user (taking their group assignment periods into account).

Optional params: `year` (int 2000–2037), `filter[users_id]` (int, multi/CSV), `page`, `items_per_page` (≤100). Response: `{"paging": {...}, "data": [{"users_id": int, "days": [nonbusiness day objects for that user in the span]}]}`.

```bash
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v2/usersNonbusinessDays?year=2026&filter[users_id]=12345'
```

## 10. User ↔ nonbusiness group assignments — `/v3/usersNonbusinessGroups`

Validity periods assigning a user to a nonbusiness group (e.g. user moves state → new period).

| Method & Path | Purpose |
|---|---|
| `GET /v3/usersNonbusinessGroups` | List; optional `filter[users_id]`, `filter[nonbusiness_groups_id]` (both multi/CSV), `page`, `items_per_page` |
| `GET /v3/usersNonbusinessGroups/{id}` | Single |
| `POST /v3/usersNonbusinessGroups` | Create; required `users_id`, `nonbusiness_groups_id`, `date_since` (YYYY-MM-DD); optional `date_until` (string\|null) |
| `PUT /v3/usersNonbusinessGroups/{id}` | Update; optional `nonbusiness_groups_id`, `date_since`, `date_until` |
| `DELETE /v3/usersNonbusinessGroups/{id}` | Delete → `{"success": true}` |

Object (in `data`): `id`, `users_id`, `nonbusiness_groups_id` (int|null), `date_since`, `date_until` (string|null).

```bash
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"users_id":12345,"nonbusiness_groups_id":2,"date_since":"2026-08-01"}' \
  'https://my.clockodo.com/api/v3/usersNonbusinessGroups'
```

---

## 11. Work times — `GET /v2/workTimes` (read-only)

Attendance/work time per day, derived from time entries and work-time tracking. **Cannot be edited directly** — edit the underlying time entries or use change requests (below). Valid data exists from **2023-08-21** onward.

**Required query params:** `date_since` (YYYY-MM-DD), `date_until` (YYYY-MM-DD), `users_id` (int).

**Response:** `{"paging": {...}, "work_time_days": [workTimeDay]}` where workTimeDay =

| Field | Type | Meaning |
|---|---|---|
| `date` | string (date) | Day |
| `users_id` | int | User |
| `offset` | int | Extra work time (seconds) not resulting from intervals; only for days before 2023-01-01; may be negative. Legacy artifact |
| `intervals` | array | `{time_since: ISO8601 UTC datetime, time_until: ISO8601 UTC datetime | null}` — `time_until` null = still running |

```bash
curl -u "$EMAIL:$APIKEY" -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  'https://my.clockodo.com/api/v2/workTimes?date_since=2026-07-01&date_until=2026-07-09&users_id=12345'
```

---

## 12. Work time change requests — `/v2/workTimes/changeRequests`

The only way to modify work times via API. One pending request per user+day; a new POST for the same day **overwrites** the pending one (returned as `replaced_change_request`). If the user may edit that day without approval, changes are applied immediately (`approved_immediately: true`).

| Method & Path | Purpose |
|---|---|
| `GET /v2/workTimes/changeRequests` | List; optional `date_since`, `date_until` (YYYY-MM-DD), `users_id` (int), `teams_id` (int/null, multi/CSV), `status` (1\|2), `scope=approve` (only requests the caller can approve/declined ones), `sort` (id/date), `page`, `items_per_page` |
| `POST /v2/workTimes/changeRequests` | Create; required `date` (YYYY-MM-DD), `users_id`, `changes[]` (each: `type` 1\|2, `time_since`, `time_until` ISO 8601 UTC) |
| `POST /v3/workTimes/changeRequests/{id}/approve` | **CURRENT approve** (v3!); optional JSON body `{"approve_violations": true}` to approve despite working-time rule violations → `{"success": true}` |
| `POST /v2/workTimes/changeRequests/{id}/approve` | DEPRECATED (use v3) → `{"change_request": null}` |
| `POST /v2/workTimes/changeRequests/{id}/decline` | Decline (flagged deprecated in spec, but no v3 replacement exists yet — still the way to decline) → declined changeRequest object |
| `DELETE /v2/workTimes/changeRequests/{id}` | Withdraw a pending request → `{"change_request": null}`. Declined requests cannot be deleted |

**changeRequest object:** `id`, `date`, `users_id`, `status`, `created_at` (ISO 8601), `declined_at` (string|null), `declined_by` (int|null), `changes[]` (`type`, `time_since`, `time_until`).

**Enums:** request `status`: `1` Requested (pending) · `2` Declined. Change interval `type`: `1` add time · `2` remove time. (Approved requests disappear from the list — they are applied to work times and the approve response returns `change_request: null` / `success: true`.)

**POST create response:** `{"change_request": {...}|null, "replaced_change_request": {...}|null, "approved_immediately": bool}` (`change_request` is null when applied immediately).

```bash
# Request adding 09:00-12:30 UTC on 2026-07-08 for user 12345
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' \
  -d '{"date":"2026-07-08","users_id":12345,
       "changes":[{"type":1,"time_since":"2026-07-08T09:00:00Z","time_until":"2026-07-08T12:30:00Z"}]}' \
  'https://my.clockodo.com/api/v2/workTimes/changeRequests'

# Approve request 777 (current v3 endpoint), overriding rule violations
curl -u "$EMAIL:$APIKEY" -X POST \
  -H 'X-Clockodo-External-Application: MyApp;tech@example.com' \
  -H 'Content-Type: application/json' -d '{"approve_violations":true}' \
  'https://my.clockodo.com/api/v3/workTimes/changeRequests/777/approve'
```

---

## How the pieces relate

- **Vacation balance (days)** for user U in year Y = `holidaysQuota.count` applicable to Y (row where `year_since <= Y <= year_until|∞`) + `holidaysCarry.count` for Y − days consumed by **absences of type 1** (status approved) in Y. `count_days` on the absence is what is deducted; half days possible (`half_day`, .5 counts).
- **Overtime balance (hours)** = worked time (work times / time entries) − target hours (from `/targethours` rows covering the period, minus nonbusiness days) + `overtimeCarry.hours` for the year − `overtimeReductions.hours` − hours of **absences type 3** (`count_hours`). `compensation_daily`/`compensation_monthly` in targethours auto-swallow that much overtime.
- **Target hours × nonbusiness days:** on a nonbusiness day that applies to the user (via their `usersNonbusinessGroups` assignment → group's `nonbusinessDays`; resolved list at `usersNonbusinessDays`), target hours are reduced to 0 (or 50% for `half_day`). Absence types 8/9 apply planned hours (presence-like), other types credit hours against the day's target (weekly rows: see `absence_fixed_credit`).
- **Work times vs entries:** work times are attendance per day; they are read-only via `/v2/workTimes` and changed only through change requests (or by editing time entries `/v2/entries`). Aggregated per-user reports incl. holiday/overtime summaries also exist at `GET /userreports` (`year` required, `type` 0–4 controls detail level).
- Absences and quotas/carryovers use **days**; overtime carry/reductions, work times and target hours use **hours** (target compensation on write: **minutes**). Watch units.
