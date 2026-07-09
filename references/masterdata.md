# Clockodo API — Master Data Reference

Condensed reference for master data resources: customers, projects, subprojects, services, lump sum services, rates, register.
Source: official OpenAPI spec, version 2026-07-08. Full docs: https://docs.clockodo.com/

## General conventions

- **Base URL:** `https://my.clockodo.com/api/...` (version prefix is part of the path, e.g. `/api/v3/customers`)
- **Auth (choose one):**
  - Headers: `X-ClockodoApiUser: <email>` and `X-ClockodoApiKey: <api key>`
  - HTTP Basic Auth with email + API key
- **Mandatory identification header:** `X-Clockodo-External-Application: <app or company name>;<technical contact email>`
- **Content type:** send JSON bodies (`Content-Type: application/json`); responses are JSON. `Accept-Language: en|de|fr` switches localized texts.
- **Response envelope:** v2/v3/v4 endpoints wrap the payload in `{"data": ...}` — a single object for item endpoints, an array for lists. List responses additionally carry a `paging` object:
  ```json
  { "paging": { "items_per_page": int, "current_page": int, "count_pages": int, "count_items": int }, "data": [ ... ] }
  ```
- **Pagination:** list endpoints accept `page` (int, ≥1) and `items_per_page` (int, 1–5000).
- **Filters:** passed as a deep object, e.g. `filter[active]=1&filter[fulltext]=acme`.
- **Sorting:** `sort` accepts `id`, `name`, `active` (prefix `-` for descending), e.g. `sort[]=-name`.
- **DELETE options:** master data DELETE endpoints (except rates) accept `dry_run=1` (simulate only) and `force=1` (delete despite existing relations). Response: `{"success": true}`.
- **Rate limiting:** HTTP 429 on excess. Defaults per user: 900/min, 2,250/15 min, 4,500/h, 20,000/day. Respect `Retry-After`, use exponential backoff.
- **Versions:** current master-data versions are `/v3/customers`, `/v4/projects`, `/v3/subprojects`, `/v4/services`, `/v4/lumpSumServices`, `/v4/rates`. Older paths (`/api/customers`, `/api/v2/customers`, ...) are superseded — always use the versions below. `register` remains unversioned at `/api/register`.
- **Surcharges:** the former `/api/v2/surcharges` resource no longer exists in the public API spec.
- **Hourly rates moved:** per-object hourly-rate fields on customers/projects/services are gone; billing rates are now managed centrally via the **rates** resource (see below).

Common curl skeleton used in all examples below (`curl -s ...` stands for these headers):

```bash
curl -s -H "X-ClockodoApiUser: frank@example.com" \
     -H "X-ClockodoApiKey: $CLOCKODO_API_KEY" \
     -H "X-Clockodo-External-Application: my-tool;frank@example.com" \
     -H "Content-Type: application/json" \
     ...
```

---

## Customers — `/api/v3/customers`

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v3/customers` | List (paginated) → `{paging, data: [Customer]}` |
| GET | `/api/v3/customers/[ID]` | Get one → `{data: Customer}` |
| POST | `/api/v3/customers` | Create (required: `name`) |
| PUT | `/api/v3/customers/[ID]` | Update (all fields optional) |
| DELETE | `/api/v3/customers/[ID]` | Delete (`dry_run`, `force`) → `{"success": true}` |
| GET | `/api/v3/customers/countProjects` | Active/inactive project counts per customer |

### Customer object / body fields

| Field | Type | Notes |
|---|---|---|
| `id` | int | read-only |
| `name` | string(100) | **required on POST** |
| `number` | string(50)\|null | freely selectable customer number |
| `active` | bool | active status |
| `billable_default` | bool | whether time on this customer is billable by default; projects/entries inherit this |
| `color` | int\|null | 1 BloodOrange, 2 Sunflower, 3 LightGreen, 4 Caribbean, 5 Sky, 6 BrandBlue, 7 BluePurple, 8 Magenta, 9 ChewingGum |
| `note` | string(1000)\|null | visible only to admins / `manage_customers_and_projects` |
| `bill_service_id` | string(50)\|null | ID in linked billing application (elevated access only) |
| `service_assignments` | array\<int> | service IDs assigned to this customer |
| `test_data` | bool | read-only |

### List query parameters

- `filter[active]` (bool), `filter[fulltext]` (string)
- `page`, `items_per_page` (1–5000), `sort[]` (`id|name|active`, `-` prefix descending)
- `scope=manageAccess` — restrict to customers the user may manage

### `countProjects`

- Query: `customers_id` (single int, array `customers_id[]=1&customers_id[]=2`, or CSV string), optional `scope=manageAccess`
- Returns `data: [{customers_id, active, inactive}]` (project counts)

### Examples

```bash
# List active customers, page 1
curl -s ... "https://my.clockodo.com/api/v3/customers?filter[active]=1&page=1"

# Create a customer
curl -s ... -X POST "https://my.clockodo.com/api/v3/customers" \
  -d '{"name":"ACME GmbH","number":"K-1001","billable_default":true,"note":"Key account","color":6}'
```

---

## Projects — `/api/v4/projects`

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v4/projects` | List (paginated) → `{paging, data: [Project]}` |
| GET | `/api/v4/projects/[ID]` | Get one → `{data: Project}` |
| POST | `/api/v4/projects` | Create (required: `name`, `customers_id`) |
| PUT | `/api/v4/projects/[ID]` | Update (all fields optional) |
| DELETE | `/api/v4/projects/[ID]` | Delete (`dry_run`, `force`) → `{"success": true}` |
| PUT | `/api/v4/projects/[ID]/complete` | Body `{"completed": bool}` — (un)complete a project |
| PUT | `/api/v3/projects/[ID]/setBilled` | Body `{"billed": bool, "billed_money": number|null}` — mark billed |
| POST | `/api/v2/projects/[ID]/createNextInterval` | Retainer projects: create next budget interval → `{data: Subproject}` |

### Project object / body fields

| Field | Type | Notes |
|---|---|---|
| `id` | int | read-only |
| `customers_id` | int | **required on POST**; owning customer |
| `name` | string(100) | **required on POST** |
| `number` | string(50)\|null | project number |
| `active` | bool | status |
| `billable_default` | bool | default billability for entries on this project |
| `budget` | object\|null | see budget object below; `null` = no budget |
| `note` | string(1000)\|null | only with access rights |
| `deadline` | string\|null | `YYYY-MM-DD`; project auto-completes on this date if `automatic_completion` is true |
| `start_date` | string\|null | `YYYY-MM-DD`; date the project becomes available for time tracking |
| `automatic_completion` | bool | complete automatically when deadline is reached |
| `service_assignments` | array\<int> | service IDs available on this project (needs `manage_services`) |
| `bill_service_id` | string(50)\|null | ID in linked billing application |
| `completed` | bool | read-only here — set via `/complete` endpoint |
| `completed_at` | datetime\|null | read-only |
| `billed_money` | float\|null | read-only here — set via `setBilled` |
| `billed_completely` | bool\|null | read-only here — set via `setBilled` |
| `revenue_factor` | float\|null | read-only, see below |
| `count_subprojects` | int | read-only |
| `test_data` | bool | read-only |

### Budget object (POST/PUT `budget`)

| Field | Type | Notes |
|---|---|---|
| `monetary` | bool | true = money budget, false = hours budget |
| `hard` | bool | true = hard budget (must not be exceeded), false = soft |
| `amount` | number\|null | **required if a budget object is sent**; > 0 for own/interval budgets; must be `null`/`0` when `from_subprojects=true` |
| `from_subprojects` | bool | budget is the sum of subproject budgets |
| `interval` | int\|null | recurring (retainer) budget: 0 weekly, 1 monthly, 2 quarterly, 3 yearly (requires retainer module) |
| `notification_thresholds` | array | threshold notifications (requires budget-notifications module) |
| `subprojects_budget_total` | number | read-only in responses |

**Budget/rate mechanics (gotchas):** billability cascades customer → project/subproject → entry via `billable_default`. A budget is either monetary (`monetary=true`) or hour-based, and either hard or soft (`hard`). `revenue_factor` is the multiplier for revenues/hourly rates to get effective values: `1` for no/soft budget, `null` for a hard-budget project not yet completed, and e.g. `0.25` for a hard-budget project completed at 400% budget usage. Interval budgets make a project a retainer; `createNextInterval` opens the next interval (returned as a subproject).

### List query parameters

- `filter[customers_id]` (int), `filter[active]` (bool), `filter[completed]` (bool), `filter[fulltext]` (string)
- `page`, `items_per_page`, `sort[]` (`id|name|active`), `scope=manageAccess`

### Examples

```bash
# List active projects of customer 12345
curl -s ... "https://my.clockodo.com/api/v4/projects?filter[customers_id]=12345&filter[active]=1"

# Create a project with a hard money budget of 10000
curl -s ... -X POST "https://my.clockodo.com/api/v4/projects" \
  -d '{"name":"Website Relaunch","customers_id":12345,"billable_default":true,
       "budget":{"monetary":true,"hard":true,"amount":10000,"from_subprojects":false},
       "deadline":"2026-12-31","automatic_completion":true}'

# Complete project 777
curl -s ... -X PUT "https://my.clockodo.com/api/v4/projects/777/complete" -d '{"completed":true}'
```

---

## Subprojects — `/api/v3/subprojects`

Sub-units of a project with their own budget/billing state; retainer intervals are represented as subprojects.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v3/subprojects` | List (paginated) → `{paging, data: [Subproject]}` |
| GET | `/api/v3/subprojects/[ID]` | Get one |
| POST | `/api/v3/subprojects` | Create (required: `projects_id`, `name`) |
| PUT | `/api/v3/subprojects/[ID]` | Update (all optional; `projects_id` cannot be changed) |
| DELETE | `/api/v3/subprojects/[ID]` | Delete (`dry_run`, `force`) → `{"success": true}` |
| PUT | `/api/v3/subprojects/[ID]/complete` | Body `{"completed": bool}` |

### Subproject object / body fields

| Field | Type | Notes |
|---|---|---|
| `id` | int | read-only |
| `projects_id` | int | **required on POST**; parent project |
| `name` | string | **required on POST** |
| `number` | string\|null | subproject number |
| `active` | bool | status |
| `billable_default` | bool | default billability |
| `budget` | object\|null | `{monetary, hard, amount, notification_thresholds}` — like project budget but without `from_subprojects`/`interval` |
| `note` | string\|null | annotations |
| `start_date` / `deadline` | string\|null | `YYYY-MM-DD` |
| `automatic_completion` | bool | complete on deadline |
| `service_assignments` | array\<int> | assigned services |
| `bill_service_id` | string\|null | billing application ID |
| `completed`, `completed_at`, `billed`, `billed_money`, `billed_completely`, `revenue_factor` | — | read-only; `completed` via `/complete`; `revenue_factor` same semantics as projects |

### List query parameters

- `filter[projects_id]` (int), `filter[active]` (bool), `filter[completed]` (bool), `filter[fulltext]` (string)
- `page`, `items_per_page`, `sort[]`

### Example

```bash
curl -s ... -X POST "https://my.clockodo.com/api/v3/subprojects" \
  -d '{"projects_id":777,"name":"Phase 1","budget":{"monetary":false,"hard":false,"amount":80}}'
```

---

## Services — `/api/v4/services`

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v4/services` | List (paginated) → `{paging, data: [Service]}` |
| GET | `/api/v4/services/[ID]` | Get one |
| POST | `/api/v4/services` | Create (required: `name`) |
| PUT | `/api/v4/services/[ID]` | Update (all optional) |
| DELETE | `/api/v4/services/[ID]` | Delete (`dry_run`, `force`) → `{"success": true}` |

### Service object / body fields

| Field | Type | Notes |
|---|---|---|
| `id` | int | read-only |
| `name` | string(100) | **required on POST** |
| `number` | string(50)\|null | service number |
| `active` | bool | availability for time tracking |
| `note` | string(1000)\|null | admins / `manage_services` only |
| `bill_service_id` | string\|null | ID in linked billing application |

List filters: `filter[active]`, `filter[fulltext]`; plus `page`, `items_per_page`, `sort[]`, `scope`.

### Examples

```bash
curl -s ... "https://my.clockodo.com/api/v4/services?filter[active]=1"

curl -s ... -X POST "https://my.clockodo.com/api/v4/services" \
  -d '{"name":"Consulting","number":"S-01","active":true}'
```

---

## Lump sum services — `/api/v4/lumpSumServices`

Fixed-price services referenced by lump-sum entries. Note the camelCase path (was `lumpsumservices` in v2).

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v4/lumpSumServices` | List (paginated) → `{paging, data: [LumpSumService]}` |
| GET | `/api/v4/lumpSumServices/[ID]` | Get one |
| POST | `/api/v4/lumpSumServices` | Create (required: `name`, `price`) |
| PUT | `/api/v4/lumpSumServices/[ID]` | Update (all optional) |
| DELETE | `/api/v4/lumpSumServices/[ID]` | Delete (`dry_run`, `force`) → `{"success": true}` |

### LumpSumService object / body fields

| Field | Type | Notes |
|---|---|---|
| `id` | int | read-only |
| `name` | string(100) | **required on POST** |
| `price` | float | **required on POST** — price per unit |
| `unit` | string(6)\|null | measurement unit, e.g. "km", "piece" |
| `number` | string(50)\|null | reference number |
| `active` | bool | status |
| `note` | string(1000)\|null | admins / `manage_services` only |

List filters: `filter[active]`, `filter[fulltext]`; plus `page`, `items_per_page`, `sort[]`.

### Example

```bash
curl -s ... -X POST "https://my.clockodo.com/api/v4/lumpSumServices" \
  -d '{"name":"Setup fee","price":499.0,"unit":"piece","active":true}'
```

---

## Rates — `/api/v4/rates`

Central hourly-rate rules. Rates replace the per-customer/per-project/per-service hourly-rate fields of older API versions: a rate binds an `hourly_rate` to combinations of customers, projects, services and users; the most specific matching rate wins, with `position` defining precedence among rates.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v4/rates` | List all rates → `{data: [Rate]}` (no pagination/filters) |
| GET | `/api/v4/rates/[ID]` | Get one |
| POST | `/api/v4/rates` | Create (required: `hourly_rate`) |
| PUT | `/api/v4/rates/[ID]` | Update |
| DELETE | `/api/v4/rates/[ID]` | Delete → `{"success": true}` (no `dry_run`/`force`) |
| PUT | `/api/v4/rates/default` | Body `{"hourly_rate": number}` — set the company default rate → `{data: {hourly_rate}}` |
| PUT | `/api/v4/rates/[ID]/sort` | Body `{"ids": [int, ...]}` — reorder rate precedence → `{data: {success}}` |

### Rate object / body fields

| Field | Type | Notes |
|---|---|---|
| `id` | int\|null | read-only; `null` for the implicit default rate in listings |
| `parent_rate_id` | int\|null | POST only — create as refinement of an existing rate |
| `customer_ids` | array\<int> | max 50; empty = applies to all customers |
| `project_ids` | array\<int> | max 50 |
| `service_ids` | array\<int> | max 50 |
| `user_ids` | array\<int> | max 50 |
| `hourly_rate` | float | **required on POST**; 0–99999999.99 |
| `position` | int | read-only; precedence order (change via `/sort`) |
| `test_data` | bool | read-only |

Duplicate scope combinations are rejected with a `RateAlreadyExists` error (HTTP 400).

### Examples

```bash
# Rate: 120/h for customer 12345, service 42, any user
curl -s ... -X POST "https://my.clockodo.com/api/v4/rates" \
  -d '{"hourly_rate":120,"customer_ids":[12345],"service_ids":[42]}'

# Set company default hourly rate
curl -s ... -X PUT "https://my.clockodo.com/api/v4/rates/default" -d '{"hourly_rate":95}'
```

---

## Register — `POST /api/register`

Creates a **new clockodo account** (company sign-up). Unversioned path. Called without account credentials (it *returns* the API key), but still send the `X-Clockodo-External-Application` header.

### Parameters

| Param | Type | Req | Meaning |
|---|---|---|---|
| `companies_name` | string(100) | yes | Company name |
| `name` | string(100) | yes | Name of the administrator |
| `email` | string | yes | E-mail address of the administrator |
| `rfs` | string\|null | no | Name of the external application making the registration |
| `bs` | string\|null | no | Preselected billing application |
| `gtc_agreed` | string\|null | no | Clockodo terms accepted |

### Response

```json
{ "success": true, "user": { ...user/settings object... }, "apikey": "...", "first_login_key": "..." }
```

### Example

```bash
curl -s -H "X-Clockodo-External-Application: my-tool;frank@example.com" \
  -H "Content-Type: application/json" \
  -X POST "https://my.clockodo.com/api/register" \
  -d '{"companies_name":"ACME GmbH","name":"Frank Admin","email":"admin@acme.example","gtc_agreed":"1"}'
```
