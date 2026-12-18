"""Read-only alert watcher for the HS-BOX poll log (GB-480, hardened under GB-484).

    python -m tools.hs_alert --csv <hswatch.csv> [--once] [--toast]

What it is for: the HS-BOX poller (outside this repository) appends one row per box every 30 s to a CSV with
ping, HTTP status and the miner API's uptime, hardware errors and hashrate. This watcher reads that CSV and
raises an alert when a box needs a person, so a stopped miner does not sit unnoticed for a day.

It reads a file. It sends no request to any miner, runs no power command and never touches a plug: the HS-BOXes
share one supply and the owner's rule is that nothing may cut power to them automatically. An alert is a line
appended to an alert log, a state file, and optionally a local Windows toast. Nothing goes to the network.

Alert kinds, each raised once when it starts and once when it clears (not every poll):

- link_down:     no ping for `--polls` rows in a row (the box is off the LAN).
- miner_dead:    it pings but the miner API gave no usable uptime for `--polls` rows (the miner process is not
                 running, the signature of the 12-15 stop on HS-BOX #1: web layer and fans alive).
- stalled:       uptime did not advance for `--polls` rows (a frozen miner process that still answers).
- not_hashing:   the 20 s hashrate was zero for `--polls` rows while the API answered.
- poller_silent: a box's newest row is older than `--stale-minutes` (the poller died, or the box vanished
                 from the file). Nothing else is judged for that box while it is silent.
- csv_unreadable: the file has lines but none is a valid row (a changed layout, a corrupt file).
- restarted:     uptime went backwards (an information line, raised once, never "cleared").
- watcher_error: the watcher itself hit an error and kept going (logged once per distinct message).

Hardening (GB-484, from a fresh review): every loop pass is guarded, so one bad input cannot end an unattended
process silently; the file is read as positional columns from its tail with a BOM and bad bytes tolerated; a lost
or foreign state file is replaced, never trusted; control characters are stripped from anything written or shown;
history is never replayed after a state loss; a partial last line is never read as data.

Known limits, not fixed: the file's timestamps are local wall-clock, so for up to an hour after a daylight-saving
fall-back a box's rows look old and are skipped; only the last 256 KiB of the file is read, so a restart older than
about a day, while the watcher was down, is not reported; the watcher cannot alert about its own death (its state
file carries a `checked_at` heartbeat for something else to read).
"""
import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

DEFAULT_POLLS = 3          # consecutive rows; the poller writes one every 30 s, so 3 rows is 90 s
DEFAULT_STALE_MINUTES = 5  # a newest row older than this means the poller (or the box's rows) stopped
MIN_INTERVAL = 10          # seconds between reads of the CSV when looping
KINDS = ("link_down", "miner_dead", "stalled", "not_hashing", "poller_silent")
COLUMNS = 8                # ts,box,ping_ms,http_status,elapsed_s,hw_errors,mhs_av,mhs_20s
MAX_BOXES = 16
MAX_FIELD = 40
TAIL_BYTES = 262144        # about 1.2 days of two boxes at one row per 30 s
FUTURE_SLACK = timedelta(days=1)
MAX_TOASTS_PER_RUN = 3

_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def clean(text):
    """Text safe to write to a log line or show: control characters replaced, length capped."""
    return _CONTROL.sub("?", str(text))[:MAX_FIELD]


def _num(text):
    """A finite number or None. nan, inf and words are 'no value'."""
    try:
        v = float(text)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def read_tail(path):
    """The file's last whole lines as text. A partial last line (no newline yet) is left for the next read."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        start = max(0, size - TAIL_BYTES)
        f.seek(start)
        data = f.read()
    if start > 0:
        cut = data.find(b"\n")
        data = data[cut + 1:] if cut >= 0 else b""
    data = data[:data.rfind(b"\n") + 1]
    return data.decode("utf-8", errors="replace").lstrip("\ufeff")


def parse_rows(text, now):
    """(rows, nonblank_lines). A row is a dict; anything that is not exactly eight fields with a parseable,
    not-future timestamp is dropped. Each physical line stands alone, so a newline inside a quoted field cannot
    forge a second row."""
    rows, nonblank = [], 0
    for line in text.splitlines():
        if not line.strip() or line.lstrip().lower().startswith("ts,"):
            continue                          # blank, or the header (a poller restart can repeat it)
        nonblank += 1
        try:
            fields = next(csv.reader([line]))
        except (csv.Error, StopIteration):
            continue
        if len(fields) != COLUMNS:
            continue
        try:
            ts = datetime.fromisoformat(fields[0].strip())
        except ValueError:
            continue
        if ts.tzinfo is not None or ts > now + FUTURE_SLACK:
            continue
        box = clean(fields[1].strip())
        if not box:
            continue
        rows.append({"ts": ts, "box": box, "ping": bool(fields[2].strip()),
                     "up": _num(fields[4]), "hr": _num(fields[7])})
    rows.sort(key=lambda r: r["ts"])
    return rows, nonblank


def conditions(history, polls):
    """Which alert kinds hold for one box, from its rows (oldest first). Needs `polls` rows to say yes."""
    last = history[-polls:]
    if len(last) < polls:
        return set()
    if all(not r["ping"] for r in last):
        return {"link_down"}                 # a box off the LAN says nothing else
    if all(r["ping"] and r["up"] is None for r in last):
        return {"miner_dead"}                # no API means no uptime or hashrate to judge
    held = set()
    ups = [r["up"] for r in last]
    if all(u is not None for u in ups) and len(set(ups)) == 1:
        held.add("stalled")
    hrs = [r["hr"] for r in last]
    if all(h is not None and h <= 0 for h in hrs):
        held.add("not_hashing")
    return held


def _iso(dt):
    return dt.replace(microsecond=0).isoformat()


def _fresh_state():
    return {"boxes": {}, "meta": {}}


def _valid_box_state(st):
    if not isinstance(st, dict):
        return False
    if not isinstance(st.get("active"), list) or not all(k in KINDS for k in st["active"]):
        return False
    up = st.get("last_up")
    if up is not None and (isinstance(up, bool) or not isinstance(up, (int, float)) or not math.isfinite(up)):
        return False
    try:
        datetime.fromisoformat(st.get("last_ts"))
    except (TypeError, ValueError):
        return False
    return True


def load_state(path):
    """The saved state, or a fresh one if the file is missing, not JSON, or any shape but ours. Entries that are
    not valid are dropped one by one; a lost entry is seeded again from the file, never replayed."""
    try:
        with open(path) as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return _fresh_state()
    if not isinstance(raw, dict) or not isinstance(raw.get("boxes"), dict):
        return _fresh_state()
    boxes = {k: v for k, v in raw["boxes"].items() if isinstance(k, str) and _valid_box_state(v)}
    meta = raw.get("meta") if isinstance(raw.get("meta"), dict) else {}
    return {"boxes": dict(list(boxes.items())[:MAX_BOXES]), "meta": meta}


def save_state(path, state):
    tmp = str(path) + ".tmp"
    if os.path.islink(tmp):
        os.remove(tmp)
    with open(tmp, "w") as f:
        json.dump(state, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def evaluate(rows, state, now, polls=DEFAULT_POLLS, stale_minutes=DEFAULT_STALE_MINUTES):
    """Turn rows into events. `state` is {"boxes": {box: {...}}, "meta": {...}} and is updated in place.
    Returns a list of (ts_text, box, kind, text). A box with no saved state is seeded from the end of the file
    without replaying its history; only what is true now is reported."""
    events = []
    by_box = {}
    for r in rows:
        if r["box"] in by_box or len(by_box) < MAX_BOXES:
            by_box.setdefault(r["box"], []).append(r)
    stale_after = timedelta(minutes=stale_minutes)
    for box in list(dict.fromkeys(list(by_box) + list(state["boxes"])))[:MAX_BOXES]:
        hist = by_box.get(box, [])
        st = state["boxes"].get(box)
        if st is None:
            ups = [r["up"] for r in hist if r["up"] is not None]
            st = {"active": [], "last_ts": _iso(hist[-1]["ts"]), "last_up": ups[-1] if ups else None}
            state["boxes"][box] = st
        else:
            last_ts = datetime.fromisoformat(st["last_ts"])
            prev = st["last_up"]
            for r in hist:
                if r["ts"] <= last_ts:
                    continue
                if r["up"] is not None:
                    if prev is not None and r["up"] < prev - 1:
                        events.append((_iso(r["ts"]), box, "restarted",
                                       "uptime went back from %d s to %d s" % (prev, r["up"])))
                    prev = r["up"]
                last_ts = r["ts"]
            st["last_ts"] = _iso(last_ts)
            st["last_up"] = prev
        newest = datetime.fromisoformat(st["last_ts"])
        silent = now - newest > stale_after
        held = {"poller_silent"} if silent else conditions(hist, polls)
        before = set(st["active"])
        stamp = _iso(now) if silent else st["last_ts"]
        for kind in KINDS:
            if kind in held and kind not in before:
                events.append((stamp, box, kind, "started"))
            if kind in before and kind not in held:
                events.append((stamp, box, kind, "cleared"))
        st["active"] = [k for k in KINDS if k in held]
    return events


def _unreadable_events(state, now, rows, nonblank):
    """csv_unreadable: lines exist but none is a valid row."""
    held = nonblank > 0 and not rows
    was = bool(state["meta"].get("unreadable"))
    state["meta"]["unreadable"] = held
    if held and not was:
        return [(_iso(now), "csv", "csv_unreadable", "started")]
    if was and not held:
        return [(_iso(now), "csv", "csv_unreadable", "cleared")]
    return []


def format_event(ev):
    ts, box, kind, text = ev
    return "%s %s %s: %s" % (clean(ts), clean(box), clean(kind), clean(text))


def toast(message):
    """A local Windows notification. No network. Any failure is swallowed: the log line is the record."""
    if os.name != "nt":
        return
    script = (
        "Add-Type -AssemblyName System.Windows.Forms;"
        "$n=New-Object System.Windows.Forms.NotifyIcon;"
        "$n.Icon=[System.Drawing.SystemIcons]::Warning;$n.Visible=$true;"
        "$n.ShowBalloonTip(15000,'HS-BOX',$env:HS_ALERT_TEXT,'Warning');Start-Sleep -Seconds 16;$n.Dispose()"
    )
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0",
                       "powershell.exe")
    env = dict(os.environ, HS_ALERT_TEXT=clean(message))
    try:
        subprocess.Popen([exe, "-NoProfile", "-WindowStyle", "Hidden", "-Command", script], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:
        pass


def run_once(csv_path, log_path, state_path, polls, use_toast, stale_minutes=DEFAULT_STALE_MINUTES, now=None):
    now = now or datetime.now()
    text = read_tail(csv_path)
    rows, nonblank = parse_rows(text, now)
    state = load_state(state_path)
    events = _unreadable_events(state, now, rows, nonblank) + evaluate(rows, state, now, polls, stale_minutes)
    state["meta"]["checked_at"] = _iso(now)
    if events:
        if os.path.islink(log_path):
            raise OSError("the alert log is a symbolic link; refusing to write through it")
        with open(log_path, "a") as f:
            for ev in events:
                f.write(format_event(ev) + "\n")
    save_state(state_path, state)             # the log first, the state second, the toast last
    if use_toast:
        shown = [ev for ev in events if ev[3] == "started" or ev[2] == "restarted"]
        for ev in shown[:MAX_TOASTS_PER_RUN]:
            toast(format_event(ev))
        if len(shown) > MAX_TOASTS_PER_RUN:
            toast("%d more alerts, see the alert log" % (len(shown) - MAX_TOASTS_PER_RUN))
    return events


def _log_error(log_path, now, message):
    try:
        if not os.path.islink(log_path):
            with open(log_path, "a") as f:
                f.write("%s watcher watcher_error: %s\n" % (_iso(now), message))
    except OSError:
        pass


def main(argv=None):
    p = argparse.ArgumentParser(prog="hs_alert", description="Read-only alerts from the HS-BOX poll log.")
    p.add_argument("--csv", required=True, help="the poller's hswatch.csv")
    p.add_argument("--log", help="alert log (default: hswatch-alerts.log beside the CSV)")
    p.add_argument("--state", help="state file (default: hswatch-alerts.state beside the CSV)")
    p.add_argument("--polls", type=int, default=DEFAULT_POLLS, help="consecutive rows before an alert (default 3)")
    p.add_argument("--stale-minutes", type=int, default=DEFAULT_STALE_MINUTES,
                   help="alert when a box's newest row is older than this (default 5)")
    p.add_argument("--interval", type=int, default=30, help="seconds between reads when looping (min 10)")
    p.add_argument("--once", action="store_true", help="read once and exit (exit 1 if it hit an error)")
    p.add_argument("--toast", action="store_true", help="also show a local Windows notification")
    a = p.parse_args(argv)
    if a.polls < 2:
        p.error("--polls must be at least 2")
    if a.stale_minutes < 2:
        p.error("--stale-minutes must be at least 2")
    csv_path = Path(a.csv)
    log_path = Path(a.log) if a.log else csv_path.with_name("hswatch-alerts.log")
    state_path = Path(a.state) if a.state else csv_path.with_name("hswatch-alerts.state")
    paths = [os.path.realpath(x) for x in (csv_path, log_path, state_path, str(state_path) + ".tmp")]
    if len(set(paths)) != len(paths):
        p.error("--csv, --log and --state must be three different files")
    for x in (log_path, state_path, str(state_path) + ".tmp"):
        if os.path.islink(x):
            p.error("%s is a symbolic link; refusing" % x)
    last_error = None
    while True:
        failed = False
        try:
            for ev in run_once(csv_path, log_path, state_path, a.polls, a.toast, a.stale_minutes):
                print(format_event(ev), flush=True)
            last_error = None
        except Exception as e:
            failed = True
            message = "%s: %s" % (type(e).__name__, clean(e))
            if message != last_error:
                _log_error(log_path, datetime.now(), message)
                print("watcher_error: " + message, file=sys.stderr, flush=True)
                last_error = message
        if a.once:
            return 1 if failed else 0
        time.sleep(max(MIN_INTERVAL, a.interval))


if __name__ == "__main__":
    sys.exit(main())
