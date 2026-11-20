#!/usr/bin/env python3
"""Build, check, send and de-duplicate Meta Conversions API (CAPI) events.

Standard library only. Nothing goes over the network unless you run `send` with --live.

Subcommands:
  build   Raw order fields (JSON) -> a CAPI event with user_data normalised and SHA-256
          hashed the way Meta's customer information docs describe. Prints the event.
  check   Lint an event or a payload {"data": [...]} before sending: required fields,
          event_time inside the last 7 days, hashed fields really hashed, fields that must
          stay plain left plain, fbc / fbp shape, event_id present for dedup.
  send    POST the payload to the Graph API. Dry run by default: prints the URL and body
          with the token masked. Needs --live to send, plus env META_PIXEL_ID and
          META_CAPI_TOKEN. Use --test-event-code only with the code shown in Events
          Manager > Test Events; events sent with a test code are still processed.
  dedup   Compare a browser log and a server log (JSON lines, one event per line, each with
          event_name, event_id and event_time). Reports pairs that dedupe, browser-only,
          server-only, same id with a different name (will NOT dedupe), and pairs more than
          48 hours apart (will NOT dedupe).

Env:
  META_PIXEL_ID       pixel (dataset) id, for send
  META_CAPI_TOKEN     access token with permission to send events, for send
  META_GRAPH_VERSION  Graph API version, default v25.0. Meta retires versions on a
                      schedule; check the changelog and bump this.

Usage:
  python3 capi_event.py build order.json > event.json
  python3 capi_event.py check event.json
  python3 capi_event.py send event.json --test-event-code TEST12345          # dry run
  python3 capi_event.py send event.json --test-event-code TEST12345 --live   # really sends
  python3 capi_event.py dedup browser.jsonl server.jsonl

Exit code: 0 ok, 1 when check or dedup finds problems, 2 on bad input or a failed send.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HASHED = ["em", "ph", "fn", "ln", "db", "ge", "ct", "st", "zp", "country", "external_id"]
PLAIN = ["client_ip_address", "client_user_agent", "fbc", "fbp", "lead_id", "subscription_id"]
SHA = re.compile(r"^[a-f0-9]{64}$")
FBC = re.compile(r"^fb\.\d\.\d{10,13}\..+$")
FBP = re.compile(r"^fb\.\d\.\d{10,13}\.\d+$")
WINDOW = 48 * 3600


def sha(v):
    return hashlib.sha256(v.encode("utf-8")).hexdigest()


def normalise(key, v):
    v = str(v).strip()
    if key == "em":
        return v.lower()
    if key == "ph":
        return re.sub(r"\D", "", v).lstrip("0")
    if key in ("fn", "ln", "ct"):
        return re.sub(r"[\s\W\d_]+", "", v.lower())
    if key in ("st", "country"):
        return re.sub(r"[^a-z]", "", v.lower())
    if key == "zp":
        return re.sub(r"[\s-]", "", v.lower())
    if key == "ge":
        return v.lower()[:1]
    if key == "db":
        return re.sub(r"\D", "", v)
    return v


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"cannot read {path}: {e}")


def build(a):
    raw = load(a.input)
    ud = {}
    for k in HASHED:
        if raw.get(k) not in (None, ""):
            vals = raw[k] if isinstance(raw[k], list) else [raw[k]]
            ud[k] = [v if SHA.match(str(v)) else sha(normalise(k, v)) for v in vals]
    for k in PLAIN:
        if raw.get(k):
            ud[k] = raw[k]
    ev = {
        "event_name": raw.get("event_name", "Purchase"),
        "event_time": int(raw.get("event_time") or time.time()),
        "event_id": raw.get("event_id") or raw.get("order_id"),
        "action_source": raw.get("action_source", "website"),
        "event_source_url": raw.get("event_source_url"),
        "user_data": ud,
        "custom_data": {k: raw[k] for k in ("value", "currency", "content_ids", "content_type", "order_id",
                                             "num_items") if k in raw},
    }
    ev = {k: v for k, v in ev.items() if v not in (None, {}, "")}
    print(json.dumps(ev, indent=2))


def lint(ev, now):
    p = []
    for k in ("event_name", "event_time", "action_source", "user_data"):
        if k not in ev:
            p.append(f"missing {k}")
    if not ev.get("event_id"):
        p.append("no event_id: the browser and server copies cannot dedupe")
    t = ev.get("event_time")
    if isinstance(t, (int, float)):
        if t > now + 60:
            p.append("event_time is in the future")
        elif now - t > 7 * 86400:
            p.append("event_time is older than 7 days; one stale event fails the whole request")
    ud = ev.get("user_data") or {}
    if not ud:
        p.append("user_data is empty; at least one customer parameter is required")
    if ev.get("action_source") == "website":
        if not ud.get("client_user_agent"):
            p.append("website event without client_user_agent")
        if not ev.get("event_source_url"):
            p.append("website event without event_source_url")
    for k in HASHED:
        for v in (ud.get(k) if isinstance(ud.get(k), list) else [ud.get(k)] if ud.get(k) else []):
            if not SHA.match(str(v)):
                p.append(f"user_data.{k} is not a SHA-256 hash; run build first")
    for k in ("client_ip_address", "client_user_agent", "fbc", "fbp"):
        if ud.get(k) and SHA.match(str(ud[k])):
            p.append(f"user_data.{k} looks hashed; it must be sent plain")
    if ud.get("fbc") and not FBC.match(ud["fbc"]):
        p.append("fbc does not look like fb.<n>.<time>.<fbclid>")
    if ud.get("fbp") and not FBP.match(ud["fbp"]):
        p.append("fbp does not look like fb.<n>.<time>.<random>")
    if not any(ud.get(k) for k in ("em", "ph", "external_id", "fbp", "fbc", "client_ip_address")):
        p.append("weak match keys: add em, ph, external_id or fbp")
    if ev.get("event_name") == "Purchase":
        cd = ev.get("custom_data") or {}
        if "value" not in cd or "currency" not in cd:
            p.append("Purchase without custom_data.value and currency")
    return p


def check(a):
    doc = load(a.input)
    events = doc.get("data", [doc]) if isinstance(doc, dict) else doc
    now = time.time()
    bad = 0
    for i, ev in enumerate(events):
        probs = lint(ev, now)
        tag = ev.get("event_id") or f"#{i + 1}"
        if probs:
            bad += 1
            print(f"[FAIL] {ev.get('event_name', '?')} {tag}")
            for x in probs:
                print(f"   - {x}")
        else:
            print(f"[ok]   {ev.get('event_name')} {tag}")
    sys.exit(1 if bad else 0)


def send(a):
    doc = load(a.input)
    events = doc.get("data", [doc]) if isinstance(doc, dict) else doc
    bad = [e.get("event_id") for e in events if lint(e, time.time())]
    if bad:
        sys.exit(f"refusing to send: check fails for {bad}. Run `check` first.")
    body = {"data": events}
    if a.test_event_code:
        body["test_event_code"] = a.test_event_code
    ver = os.environ.get("META_GRAPH_VERSION", "v25.0")
    pixel = os.environ.get("META_PIXEL_ID", "<META_PIXEL_ID>")
    url = f"https://graph.facebook.com/{ver}/{pixel}/events"
    if not a.live:
        print(f"DRY RUN. POST {url}?access_token=***")
        print(json.dumps(body, indent=2))
        print("Add --live to send. Without --test-event-code the events count as real conversions.")
        return
    token = os.environ.get("META_CAPI_TOKEN")
    if not token or pixel.startswith("<"):
        sys.exit("set META_PIXEL_ID and META_CAPI_TOKEN in the environment")
    req = urllib.request.Request(url + "?access_token=" + token, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print(r.read().decode())
    except urllib.error.HTTPError as e:
        print(e.read().decode(), file=sys.stderr)
        sys.exit(2)


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                print(f"{path}:{n}: not JSON, skipped", file=sys.stderr)
    return out


def dedup(a):
    br, sv = read_jsonl(a.browser), read_jsonl(a.server)
    by_id = {}
    for e in sv:
        by_id.setdefault(str(e.get("event_id")), []).append(e)
    ok, name_mismatch, late, browser_only = [], [], [], []
    seen = set()
    for e in br:
        eid = str(e.get("event_id"))
        matches = by_id.get(eid, [])
        if not e.get("event_id") or not matches:
            browser_only.append(e)
            continue
        seen.add(eid)
        m = matches[0]
        if m.get("event_name") != e.get("event_name"):
            name_mismatch.append((e, m))
        elif abs(float(m.get("event_time", 0)) - float(e.get("event_time", 0))) > WINDOW:
            late.append((e, m))
        else:
            ok.append(eid)
    server_only = [e for e in sv if str(e.get("event_id")) not in seen]
    dup_server = [k for k, v in by_id.items() if len(v) > 1]
    print("## CAPI dedup check\n")
    print(f"- Browser events: {len(br)}, server events: {len(sv)}")
    print(f"- Will dedupe (same event_name + event_id within 48h): {len(ok)}")
    print(f"- Same event_id, different event_name (counted twice): {len(name_mismatch)}")
    for e, m in name_mismatch:
        print(f"    {e.get('event_id')}: browser '{e.get('event_name')}' vs server '{m.get('event_name')}'")
    print(f"- More than 48h apart (counted twice): {len(late)}")
    print(f"- Browser only (no server copy, or no event_id): {len(browser_only)}")
    for e in browser_only[:10]:
        print(f"    {e.get('event_name')} {e.get('event_id') or '(no event_id)'}")
    print(f"- Server only: {len(server_only)} (normal for orders where the browser pixel was blocked)")
    if dup_server:
        print(f"- Same event_id sent twice from the server: {', '.join(dup_server)}. "
              "Duplicates from one source are not deduped.")
    problems = len(name_mismatch) + len(late) + len(dup_server) + sum(1 for e in browser_only if not e.get("event_id"))
    sys.exit(1 if problems else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="raw order JSON -> hashed CAPI event")
    b.add_argument("input")
    c = sub.add_parser("check", help="lint an event or payload")
    c.add_argument("input")
    s = sub.add_parser("send", help="send a payload (dry run unless --live)")
    s.add_argument("input")
    s.add_argument("--test-event-code", help="code from Events Manager > Test Events, never invented")
    s.add_argument("--live", action="store_true", help="really send")
    d = sub.add_parser("dedup", help="compare browser and server event logs")
    d.add_argument("browser")
    d.add_argument("server")
    a = ap.parse_args()
    {"build": build, "check": check, "send": send, "dedup": dedup}[a.cmd](a)


if __name__ == "__main__":
    main()
