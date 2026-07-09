#!/usr/bin/env bash
# Lädt die aktuelle offizielle Clockodo-OpenAPI-Spec nach references/openapi.yaml.
# Nach dem Klonen des Repos einmal ausführen (die Spec ist ~600 KB und liegt
# deshalb nicht im Git-Repo); danach bei Bedarf zum Aktualisieren.
set -euo pipefail
cd "$(dirname "$0")/.."
curl -fsSL https://docs.clockodo.com/openapi.yaml -o references/openapi.yaml
echo "OK: references/openapi.yaml aktualisiert ($(wc -c < references/openapi.yaml) Bytes)"
grep -m1 "version:" references/openapi.yaml || true
