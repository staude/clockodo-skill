#!/usr/bin/env python3
"""clockodo.py — minimal CLI for the Clockodo API (https://my.clockodo.com/api).

Auth via environment variables:
  CLOCKODO_API_USER   email address of the Clockodo user
  CLOCKODO_API_KEY    API key (Clockodo: Personal data -> API)
  CLOCKODO_APPLICATION  optional "name;email" for X-Clockodo-External-Application
                        (defaults to "claude-clockodo-skill;<CLOCKODO_API_USER>")

Generic usage (works for EVERY endpoint):
  clockodo.py get  /v2/entries -p time_since=2026-07-01T00:00:00Z -p time_until=2026-07-31T23:59:59Z
  clockodo.py get  /v2/entries -p 'filter[customers_id]=123' --all-pages
  clockodo.py post /v2/clock -d '{"customers_id": 123, "services_id": 1, "billable": 1}'
  clockodo.py put  /v2/entries/456 -d '{"text": "new description"}'
  clockodo.py delete /v2/entries/456

Convenience commands:
  clockodo.py me                    # current user (GET /v4/users/me)
  clockodo.py clock                 # show running clock
  clockodo.py customers|projects|services|users  # quick lists (active only)

Output: pretty-printed JSON on stdout. Errors go to stderr with exit code 1.
Requires: requests (pip install requests --break-system-packages)
"""
import argparse
import json
import os
import sys
import time

import requests

BASE = "https://my.clockodo.com/api"


def die(msg: str, code: int = 1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def headers() -> dict:
    user = os.environ.get("CLOCKODO_API_USER")
    key = os.environ.get("CLOCKODO_API_KEY")
    if not user or not key:
        die(
            "Missing credentials: set CLOCKODO_API_USER and CLOCKODO_API_KEY "
            "environment variables (API key: Clockodo -> Personal data -> API)."
        )
    app = os.environ.get("CLOCKODO_APPLICATION", f"claude-clockodo-skill;{user}")
    return {
        "X-ClockodoApiUser": user,
        "X-ClockodoApiKey": key,
        "X-Clockodo-External-Application": app,
        "Accept": "application/json",
    }


def request(method: str, path: str, params=None, body=None, retries: int = 3):
    """Single API request with 429 retry. Returns parsed JSON (or {} for 204)."""
    if not path.startswith("/"):
        path = "/" + path
    url = BASE + path
    for attempt in range(retries + 1):
        resp = requests.request(method.upper(), url, headers=headers(),
                                params=params, json=body, timeout=60)
        if resp.status_code == 429 and attempt < retries:
            wait = 2 ** (attempt + 1)
            print(f"429 rate limited, retrying in {wait}s ...", file=sys.stderr)
            time.sleep(wait)
            continue
        break
    if resp.status_code >= 400:
        try:
            detail = json.dumps(resp.json(), indent=2, ensure_ascii=False)
        except ValueError:
            detail = resp.text[:2000]
        die(f"HTTP {resp.status_code} for {method.upper()} {url}\n{detail}")
    if not resp.content:
        return {}
    return resp.json()


def parse_params(pairs):
    params = {}
    for p in pairs or []:
        if "=" not in p:
            die(f"Bad -p value '{p}', expected key=value")
        k, v = p.split("=", 1)
        params[k] = v
    return params


def find_list_key(data: dict):
    """Find the key holding the list of items in a paginated response."""
    if "data" in data and isinstance(data["data"], list):
        return "data"
    for k, v in data.items():
        if k not in ("paging", "filter") and isinstance(v, list):
            return k
    return None


def get_all_pages(path: str, params: dict):
    """Follow the paging block, merging item lists across pages."""
    params = dict(params)
    params["page"] = int(params.get("page", 1))
    merged = None
    key = None
    while True:
        data = request("GET", path, params=params)
        paging = data.get("paging")
        if merged is None:
            merged = data
            key = find_list_key(data)
            if not paging or not key:
                return data  # not paginated
        else:
            merged[key].extend(data.get(key, []))
        if params["page"] >= paging.get("count_pages", 1):
            merged["paging"]["current_page"] = None
            merged["paging"]["merged_pages"] = paging.get("count_pages")
            return merged
        params["page"] += 1


def out(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    for verb in ("get", "post", "put", "delete"):
        s = sub.add_parser(verb, help=f"{verb.upper()} request to an API path")
        s.add_argument("path", help="API path, e.g. /v2/entries or /v4/users/me")
        s.add_argument("-p", "--param", action="append", dest="params",
                       metavar="key=value", help="query parameter (repeatable)")
        if verb in ("post", "put", "delete"):
            s.add_argument("-d", "--data", dest="body",
                           help="JSON request body as string")
        if verb == "get":
            s.add_argument("--all-pages", action="store_true",
                           help="follow pagination and merge all pages")

    sub.add_parser("me", help="current user (GET /v4/users/me)")
    sub.add_parser("clock", help="show clock state (GET /v2/clock)")
    quick = {
        "customers": ("/v3/customers", {"filter[active]": "true"}),
        "projects": ("/v4/projects", {"filter[active]": "true"}),
        "services": ("/v4/services", {}),
        "users": ("/v3/users", {}),
    }
    for name in quick:
        sub.add_parser(name, help=f"list active {name}")

    args = ap.parse_args()

    if args.cmd in ("get", "post", "put", "delete"):
        params = parse_params(getattr(args, "params", None))
        body = None
        if getattr(args, "body", None):
            try:
                body = json.loads(args.body)
            except json.JSONDecodeError as e:
                die(f"Invalid JSON in --data: {e}")
        if args.cmd == "get" and args.all_pages:
            out(get_all_pages(args.path, params))
        else:
            out(request(args.cmd, args.path, params=params, body=body))
    elif args.cmd == "me":
        out(request("GET", "/v4/users/me"))
    elif args.cmd == "clock":
        out(request("GET", "/v2/clock"))
    elif args.cmd in quick:
        path, params = quick[args.cmd]
        out(get_all_pages(path, params))


if __name__ == "__main__":
    main()
