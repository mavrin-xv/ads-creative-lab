#!/usr/bin/env python3
"""Turn a call log or an order log export (CSV) into the numbers a pause test needs.

Adapted from boringmarketer/boring-marketing-skills ads-incrementality-check (MIT).
Standard library only. No network. Prints markdown to stdout; writes a file only with --out.

Two subcommands:

  pause-test  Did the phone ring less (or did orders drop) while one campaign was paused?
              Before / during / (after) windows, four daily measures, the normal
              week-to-week swing of the before window, and whether the pause window
              fell below it.
  summary     How many inbound calls are missed, when, and how fast someone calls back.
              (Side use: a business that misses calls should fix that before buying ads.)

Columns are guessed from the header and the guesses are printed as an HTML comment, so
they can go into your notes. Override any guess with --<role>-col. Understands English and
Ukrainian status/direction words (common call-tracking exports) and dd.mm.yyyy dates.

Order logs (e-commerce): pass --orders. Every row then counts as one real conversion,
the customer column (email, phone or customer id, via --party-col) drives unique and
new customers, and duration, status and direction are ignored.

Timezones: aware timestamps (ending in Z or +hh:mm) are converted with --utc-offset.
If the export is naive UTC (no suffix, but known to be UTC), add --assume-utc.
Remember daylight saving: in many countries the offset changes twice a year.

Examples:
  python3 event_log.py pause-test calls.csv --before 2026-03-02:2026-03-29 \
      --during 2026-03-30:2026-04-26 --utc-offset 1 --exclude staff.txt
  python3 event_log.py pause-test orders.csv --orders --party-col customer_id \
      --before 2026-03-02:2026-03-15 --during 2026-03-16:2026-03-29
  python3 event_log.py summary calls.csv --hours "Mon-Fri 09:00-18:00,Sat 10:00-14:00"

The log holds customer phone numbers or emails. Keep exports outside the repo and out of git.
"""
import argparse
import csv
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

ROLES = {
    "time": ["createdat", "orderdate", "ordercreatedat", "processedat", "paidat", "startedat", "starttime", "start", "datetime", "date/time", "datetimeutc",
             "calldate", "callstarttime", "timestamp", "date", "time", "дата", "датачас", "час"],
    "direction": ["direction", "calldirection", "calltype", "type", "напрямок", "тип", "типдзвінка"],
    "status": ["status", "callstatus", "result", "outcome", "disposition", "answered", "статус",
               "результат"],
    "duration": ["duration", "durationseconds", "durationsec", "durationinseconds", "callduration",
                 "talktime", "billsec", "length", "тривалість", "тривалістьрозмови"],
    "from": ["from", "fromnumber", "caller", "callernumber", "callerid", "src", "хто", "абонент",
             "номерабонента"],
    "to": ["to", "tonumber", "dialednumber", "receivingnumber", "dst", "кому"],
    "party": ["participant", "participants", "contactnumber", "externalnumber", "phonenumber",
              "customernumber", "contact", "number", "customeremail", "email", "customerid",
              "customer", "phone", "клієнт", "номерклієнта"],
    "line": ["line", "phonenumberid", "phonenumbername", "inbox", "trackingnumber", "businessnumber",
             "ournumber", "did", "лінія", "номерлінії"],
}
FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M",
           "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %I:%M %p",
           "%m/%d/%y %H:%M", "%m/%d/%y %I:%M %p", "%b %d, %Y %I:%M %p", "%b %d, %Y %H:%M",
           "%d/%m/%Y %H:%M"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MISSED_WORDS = ["missed", "noanswer", "unanswered", "abandon", "busy", "notanswered", "declined",
                "rejected", "failed", "canceled", "cancelled", "пропущ", "безвідповіді", "неприйн",
                "зайнят", "скасов", "невдал"]
ANSWERED_WORDS = ["answer", "complete", "connect", "yes", "true", "success", "прийнят", "відповів",
                  "успіш", "розмова"]


def squash(s):
    return re.sub(r"[\s_\-()]", "", (s or "").strip().lower())


def find_col(header, role, forced):
    if forced:
        if forced not in header:
            sys.exit(f"--{role}-col '{forced}' is not a column. Columns: {', '.join(header)}")
        return forced
    lookup = {squash(h): h for h in header}
    for name in ROLES[role]:
        if name in lookup:
            return lookup[name]
    return None


def to_local(raw, offset_h, assume_utc):
    raw = (raw or "").strip()
    if not raw:
        return None
    dt = None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        for fmt in FORMATS:
            try:
                dt = datetime.strptime(raw, fmt)
                break
            except ValueError:
                pass
    if dt is None:
        return None
    if dt.tzinfo is None and assume_utc:
        dt = dt.replace(tzinfo=timezone.utc)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone(timedelta(hours=offset_h))).replace(tzinfo=None)
    return dt


def to_seconds(raw):
    raw = (raw or "").strip().lower()
    if not raw:
        return 0
    if re.fullmatch(r"\d+(\.\d+)?", raw):
        return int(float(raw))
    if ":" in raw:
        total = 0
        for part in raw.split(":"):
            if part.isdigit():
                total = total * 60 + int(part)
        return total
    units = {"h": 3600, "m": 60, "s": 1, "г": 3600, "х": 60, "с": 1}
    return sum(int(n) * units[u] for n, u in re.findall(r"(\d+)\s*([hmsгхс])", raw))


def last10(raw):
    d = re.sub(r"\D", "", raw or "")
    return d[-10:] if len(d) >= 10 else d


def outcome(raw, secs):
    v = squash(raw)
    if not v:
        return "answered" if secs > 0 else "missed"
    if "voicemail" in v or v == "vm" or "голосовапошта" in v:
        return "voicemail"
    if any(w in v for w in MISSED_WORDS) or v in ("no", "false", "ні"):
        return "missed"
    if any(w in v for w in ANSWERED_WORDS):
        return "answered"
    return "answered" if secs > 0 else "missed"


def is_inbound(direction_value):
    d = squash(direction_value)
    if not d:
        return True, False
    missed_dir = "missed" in d or "пропущ" in d
    inbound = missed_dir or d.startswith("in") or "incoming" in d or "inbound" in d or "вхід" in d
    return inbound, missed_dir


def read_log(path, args, label=None):
    label = label or ("order" if getattr(args, "orders", False) else "call")
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit(f"{path}: no rows")
    header = list(rows[0].keys())
    cols = {role: find_col(header, role, getattr(args, f"{role}_col", None)) for role in ROLES}
    if not cols["time"]:
        sys.exit(f"{path}: no timestamp column. Columns: {', '.join(header)}. Pass --time-col.")
    print(f"<!-- {label} columns: " + ", ".join(f"{k}={v}" for k, v in cols.items() if v) + " -->")
    drop = set()
    orders = getattr(args, "orders", False)
    if args.exclude:
        with open(args.exclude, encoding="utf-8") as f:
            lines = [x.strip().lower() for x in f if x.strip()]
            drop = {last10(x) for x in lines if last10(x)} | set(lines)
    calls, bad_time, excluded = [], 0, 0
    for r in rows:
        t = to_local(r.get(cols["time"]), args.utc_offset, args.assume_utc)
        if t is None:
            bad_time += 1
            continue
        if args.line and cols["line"] and args.line.lower() not in (r.get(cols["line"]) or "").lower():
            continue
        if orders:
            raw_id = (r.get(cols["party"] or cols["from"] or "", "") or "").strip().lower()
            num = raw_id if "@" in raw_id or not last10(raw_id) else last10(raw_id)
            if num in drop or raw_id in drop:
                excluded += 1
                continue
            calls.append({"t": t, "inbound": True, "secs": 10 ** 6, "num": num, "status": "answered"})
            continue
        inbound, missed_dir = is_inbound(r.get(cols["direction"], "") if cols["direction"] else "")
        secs = to_seconds(r.get(cols["duration"])) if cols["duration"] else 0
        if cols["party"]:
            num = last10(r.get(cols["party"]))
        elif inbound:
            num = last10(r.get(cols["from"])) if cols["from"] else ""
        else:
            num = last10(r.get(cols["to"])) if cols["to"] else ""
        if num and num in drop:
            excluded += 1
            continue
        status = "missed" if missed_dir else outcome(r.get(cols["status"]) if cols["status"] else "", secs)
        calls.append({"t": t, "inbound": inbound, "secs": secs, "num": num, "status": status})
    if bad_time:
        print(f"<!-- skipped {bad_time} rows with an unreadable timestamp -->")
    if excluded:
        print(f"<!-- excluded {excluded} rows from the --exclude list -->")
    calls.sort(key=lambda c: c["t"])
    return calls


# ---------------------------------------------------------------- pause-test

def date_span(text):
    a, b = (datetime.strptime(x, "%Y-%m-%d").date() for x in text.split(":"))
    if b < a:
        sys.exit(f"window {text}: end is before start")
    return a, b


def measure(calls, d0, d1, min_s, known_before):
    n_days = (d1 - d0).days + 1
    dates = [d0 + timedelta(i) for i in range(n_days)]
    day = defaultdict(lambda: {"in": 0, "real": 0, "uniq": set(), "new": set()})
    for c in calls:
        if not c["inbound"] or not (d0 <= c["t"].date() <= d1):
            continue
        rec = day[c["t"].date()]
        rec["in"] += 1
        if c["status"] == "answered" and c["secs"] >= min_s:
            rec["real"] += 1
        if c["num"]:
            rec["uniq"].add(c["num"])
            if c["num"] not in known_before:
                rec["new"].add(c["num"])

    def value(d, key):
        v = day[d][key]
        return len(v) if isinstance(v, set) else v

    def mean(key, keep=lambda d: True):
        chosen = [d for d in dates if keep(d)]
        return sum(value(d, key) for d in chosen) / len(chosen) if chosen else 0.0

    weeks_real, weeks_uniq = [], []
    for w in range(n_days // 7):
        wk = dates[w * 7:(w + 1) * 7]
        weeks_real.append(sum(value(d, "real") for d in wk) / 7)
        weeks_uniq.append(sum(value(d, "uniq") for d in wk) / 7)
    return {
        "days": n_days, "in": mean("in"), "real": mean("real"), "uniq": mean("uniq"),
        "new": mean("new"),
        "real_wd": mean("real", lambda d: d.weekday() < 5),
        "real_we": mean("real", lambda d: d.weekday() >= 5),
        "weeks_real": weeks_real, "weeks_uniq": weeks_uniq,
    }


def pause_test(args):
    calls = read_log(args.file, args)
    windows = [("Before", date_span(args.before)), ("During pause", date_span(args.during))]
    if args.after:
        windows.append(("After", date_span(args.after)))
    first_seen = {}
    for c in calls:
        if c["inbound"] and c["num"]:
            first_seen.setdefault(c["num"], c["t"].date())
    results = []
    for name, (d0, d1) in windows:
        known = {n for n, d in first_seen.items() if d < d0}
        results.append((name, measure(calls, d0, d1, args.min_seconds, known)))

    m = args.min_seconds
    o = getattr(args, "orders", False)
    real_l = "Orders" if o else f"Answered, {m}s or longer"
    real_s = "orders" if o else f"answered {m}s+"
    who = "customers" if o else "callers"
    print("## Pause test readout\n")
    print("| Measure, per day | " + " | ".join(f"{n} ({r['days']}d)" for n, r in results) + " |")
    print("|---|" + "---|" * len(results))
    short = "Orders" if o else f"Answered {m}s+"
    rows = [] if o else [("Inbound calls, raw", "in")]
    rows += [(real_l, "real"), (f"Unique {who}", "uniq"),
             (f"New {who} (not in the log before the window)", "new"),
             (f"{short}, weekdays", "real_wd"), (f"{short}, weekends", "real_we")]
    for label, key in rows:
        print(f"| {label} | " + " | ".join(f"{r[key]:.1f}" for _, r in results) + " |")

    before, during = results[0][1], results[1][1]
    print()
    if before["real"]:
        print(f"- {real_s.capitalize()} per day moved {100 * (during['real'] - before['real']) / before['real']:+.0f}% before -> during.")
    if len(before["weeks_real"]) >= 2:
        for key, wk_key, label in [("real", "weeks_real", real_s), ("uniq", "weeks_uniq", f"unique {who}")]:
            lo, hi = min(before[wk_key]), max(before[wk_key])
            v = during[key]
            where = "BELOW" if v < lo else ("ABOVE" if v > hi else "inside")
            print(f"- Normal weekly swing before the pause, {label}: {lo:.1f} to {hi:.1f}/day. "
                  f"Pause window {v:.1f} is {where} that range.")
    else:
        print("- The before window has fewer than two whole weeks, so there is no swing to compare. Lengthen it.")
    log_start = calls[0]["t"].date() if calls else windows[0][1][0]
    if (windows[0][1][0] - log_start).days < 60:
        print(f"- Log starts {log_start}, under 60 days before the test: 'new {who}' overcounts returning customers.")
    for name, (d0, d1) in windows:
        n = (d1 - d0).days + 1
        if n < 14:
            print(f"- Warning: {name.lower()} window is {n} days (<14). A hint, not a verdict.")
        if n % 7:
            print(f"- Warning: {name.lower()} window is not whole weeks ({n} days); weekday mix differs.")
    if before["real"] and before["real"] < 5:
        print(f"- Low volume: {before['real']:.1f} {real_s}/day before. Under ~5/day a 20% drop hides in noise; prefer 4-week windows.")


# ---------------------------------------------------------------- summary

def parse_hours(spec):
    out = {}
    for chunk in spec.split(","):
        days, rng = chunk.strip().split(" ")
        start, end = (datetime.strptime(x, "%H:%M").time() for x in rng.split("-"))
        if "-" in days:
            a, b = (DAYS.index(x) for x in days.split("-"))
            for d in range(a, b + 1):
                out[d] = (start, end)
        else:
            out[DAYS.index(days)] = (start, end)
    return out


def open_now(t, hours):
    span = hours.get(t.weekday())
    return bool(span) and span[0] <= t.time() < span[1]


def share(n, d):
    return f"{100 * n / d:.0f}%" if d else "n/a"


def summary(args):
    calls = read_log(args.file, args)
    texts = read_log(args.texts, args, "text") if args.texts else []
    hours = parse_hours(args.hours)
    inbound = [c for c in calls if c["inbound"]]
    if not inbound:
        sys.exit("No inbound calls found. Check --direction-col.")
    first, last = inbound[0]["t"].date(), inbound[-1]["t"].date()
    n_days = (last - first).days + 1
    by_status = Counter(c["status"] for c in inbound)
    real = sum(1 for c in inbound if c["status"] == "answered" and c["secs"] >= args.min_seconds)
    print(f"## Call log summary, {first} to {last} ({n_days} days)\n")
    print("| Measure | Value |\n|---|---|")
    print(f"| Inbound calls | {len(inbound)} ({len(inbound) / n_days:.1f}/day) |")
    print(f"| Unique callers | {len({c['num'] for c in inbound if c['num']})} |")
    print(f"| Answered | {by_status['answered']} ({share(by_status['answered'], len(inbound))}) |")
    print(f"| Answered {args.min_seconds}s+ | {real} ({share(real, len(inbound))}) |")
    print(f"| Missed | {by_status['missed']} ({share(by_status['missed'], len(inbound))}) |")
    print(f"| Voicemail | {by_status['voicemail']} ({share(by_status['voicemail'], len(inbound))}) |")
    for label, grp in (("in hours", [c for c in inbound if open_now(c["t"], hours)]),
                       ("after hours", [c for c in inbound if not open_now(c["t"], hours)])):
        ans = sum(1 for c in grp if c["status"] == "answered")
        print(f"| Inbound {label} | {len(grp)} ({share(len(grp), len(inbound))}), answered {share(ans, len(grp))} |")
    missed = [c for c in inbound if c["status"] != "answered"]
    wd = Counter(DAYS[c["t"].weekday()] for c in missed)
    hr = Counter(c["t"].hour for c in missed)
    print("\n**Missed by weekday:** " + ", ".join(f"{d} {wd[d]}" for d in DAYS))
    print("\n**Missed by hour:** " + ", ".join(f"{h:02d}h {n}" for h, n in sorted(hr.items())))

    win = timedelta(minutes=args.callback_window)
    outbound = defaultdict(list)
    for c in calls + texts:
        if not c["inbound"]:
            outbound[c["num"]].append(c["t"])
    answered_later = defaultdict(list)
    for c in calls:
        if c["status"] == "answered":
            answered_later[c["num"]].append(c["t"])
    waits = {"in hours": [], "after hours": []}
    totals = Counter()
    never = {}
    for c in missed:
        if not c["num"]:
            continue
        bucket = "in hours" if open_now(c["t"], hours) else "after hours"
        totals[bucket] += 1
        back = [t for t in outbound[c["num"]] if c["t"] < t <= c["t"] + win]
        reached = [t for t in answered_later[c["num"]] if c["t"] < t <= c["t"] + win]
        if back:
            waits[bucket].append((min(back) - c["t"]).total_seconds() / 60)
        elif not reached:
            never[c["num"]] = c["t"]
    print(f"\n**Follow-up on missed calls** (call{' or text' if texts else ''} back within {args.callback_window} min)\n")
    print("| Missed when | Followed up | Median wait | <=5 min | <=60 min |\n|---|---|---|---|---|")
    for bucket, w in waits.items():
        if totals[bucket]:
            med = f"{statistics.median(w):.0f} min" if w else "n/a"
            print(f"| {bucket} | {len(w)} of {totals[bucket]} | {med} | {sum(x <= 5 for x in w)} | {sum(x <= 60 for x in w)} |")
    print(f"\n**Never reached:** {len(never)} numbers.")
    if not texts:
        print("No message log (--texts): a text-back counts as no follow-up.")
    rep = Counter(c["num"] for c in inbound if c["num"])
    print(f"\n**Repeat callers:** {sum(1 for k in rep.values() if k >= 4)} numbers called 4+ times "
          "(often existing customers chasing a job, not new demand).")
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["number", "missed_at"])
            for n, t in sorted(never.items(), key=lambda x: x[1]):
                w.writerow([n, t.isoformat(sep=" ", timespec="minutes")])
        print(f"\nWrote {len(never)} numbers to {args.out}. Customer data: keep it local and out of git.")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("pause-test", "summary"):
        s = sub.add_parser(name)
        s.add_argument("file", help="call log CSV export")
        for role in ROLES:
            s.add_argument(f"--{role}-col", dest=f"{role}_col", help=f"column holding the call {role}")
        s.add_argument("--line", help="keep only rows whose line column contains this text")
        s.add_argument("--exclude", help="file of numbers to drop (staff, vendors, spam), one per line")
        s.add_argument("--min-seconds", type=int, default=30, help="answered calls shorter than this are not conversations (30)")
        s.add_argument("--utc-offset", type=float, default=0, help="local offset from UTC in hours, e.g. 1 for Central Europe in winter")
        s.add_argument("--assume-utc", action="store_true", help="treat timestamps without a zone as UTC")
        s.add_argument("--orders", action="store_true",
                       help="order log: every row is one conversion; --party-col = customer email, phone or id")
        if name == "pause-test":
            s.add_argument("--before", required=True, help="YYYY-MM-DD:YYYY-MM-DD, campaign running")
            s.add_argument("--during", required=True, help="YYYY-MM-DD:YYYY-MM-DD, campaign paused")
            s.add_argument("--after", help="YYYY-MM-DD:YYYY-MM-DD, campaign resumed (optional)")
        else:
            s.add_argument("--hours", default="Mon-Fri 09:00-18:00", help='e.g. "Mon-Fri 09:00-18:00,Sat 10:00-14:00"')
            s.add_argument("--texts", help="message log CSV, so text-backs count as follow-up")
            s.add_argument("--callback-window", type=int, default=1440, help="minutes a follow-up still counts (1440)")
            s.add_argument("--out", help="write never-reached numbers to this CSV (customer data)")
    args = p.parse_args()
    pause_test(args) if args.cmd == "pause-test" else summary(args)


if __name__ == "__main__":
    main()
