# clockodo — Claude Skill für die Clockodo-API

Ein [Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills) für Claude
(Claude Code / Cowork / claude.ai), um mit der [Clockodo](https://www.clockodo.com)-Zeiterfassung
zu arbeiten: Zeiteinträge lesen und anlegen, Stoppuhr starten/stoppen, Kunden/Projekte/
Leistungen verwalten, Abwesenheiten, Urlaub, Überstunden und Berichte abfragen.

## Setup

Der Skill erwartet zwei Umgebungsvariablen:

```bash
export CLOCKODO_API_USER="mail@example.com"   # E-Mail des Clockodo-Users
export CLOCKODO_API_KEY="..."                 # Clockodo → Persönliche Daten → API
```

Das mitgelieferte CLI-Script braucht Python 3 und `requests`.

## Struktur

| Datei | Inhalt |
|---|---|
| `SKILL.md` | Einstieg: Workflow, Konventionen, typische Rezepte |
| `references/basics.md` | Auth, **Versionstabelle pro Ressource**, Pagination, Filter, Fehlercodes |
| `references/timekeeping.md` | Zeiteinträge, Stoppuhr, Eintragsgruppen, Eintragstexte, Favoriten |
| `references/masterdata.md` | Kunden, Projekte, Subprojekte, Leistungen, Pauschalleistungen, Sätze |
| `references/workforce.md` | Abwesenheiten, Urlaub, Überstunden, Sollstunden, Arbeitszeiten |
| `references/users-reports.md` | Users, Teams, Zugriffsrechte, Berichte, Webhooks |
| `references/openapi.yaml` | Offizielle OpenAPI-Spec (docs.clockodo.com) zum Nachschlagen |
| `scripts/clockodo.py` | CLI: Auth, Pagination, 429-Retry für alle Endpunkte |
| `scripts/update_spec.sh` | Lädt/aktualisiert die OpenAPI-Spec (nach dem Klonen einmal ausführen) |
| `evals/evals.json` | Testfälle für skill-creator-Benchmarks |

> **Hinweis:** `references/openapi.yaml` (~600 KB) liegt nicht im Git-Repo —
> nach dem Klonen einmal `bash scripts/update_spec.sh` ausführen.
> Im paketierten `clockodo.skill` ist die Spec dagegen enthalten.

## Wichtig zu wissen

Die Clockodo-API ist **pro Ressource unterschiedlich versioniert** (Entries `/v2`,
Kunden `/v3`, Projekte/Leistungen `/v4`, Zielstunden unversioniert). Alte Pfade liefern
seit Mai 2026 `410 Gone`. Die Versionstabelle in `references/basics.md` und die
gebundelte OpenAPI-Spec (Stand 2026-07-08) sind die verlässliche Quelle — die
HTML-Doku-Seiten unter www.clockodo.com/en/api sind teilweise veraltet.

## CLI-Beispiele

```bash
python3 scripts/clockodo.py me
python3 scripts/clockodo.py clock
python3 scripts/clockodo.py get /v2/entries \
  -p time_since=2026-07-01T00:00:00Z -p time_until=2026-07-31T23:59:59Z --all-pages
python3 scripts/clockodo.py post /v2/clock \
  -d '{"customers_id":123,"services_id":1,"billable":1}'
```
