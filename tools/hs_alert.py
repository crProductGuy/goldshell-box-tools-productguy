"""Read-only alert watcher for the HS-BOX poll log (GB-480).

    python -m tools.hs_alert --csv <hswatch.csv> [--once] [--toast]

What it is for: the HS-BOX poller (outside this repository) appends one row per box every 30 s to a CSV with
ping, HTTP status and the miner API's uptime, hardware errors and hashrate. This watcher reads that CSV and
raises an alert when a box needs a person, so a stopped miner does not sit unnoticed for a day.

It reads a file. It sends no request to any miner, runs no power command and never touches a plug: the HS-BOXes
share one supply and the owner's rule is that nothing may cut power to them automatically. An alert is a line
appended to an alert log, a one-line state file, and optionally a local Windows toast. Nothing goes to the network.

Alert kinds, each raised once when it starts and once when it clears (not every poll):

- link_down:    no ping for `--polls` rows in a row (the box is off the LAN).
- miner_dead:   it pings but the miner API gave no uptime for `--polls` rows (the miner process is not running,
                the signature of the 12-15 stop on HS-BOX #1: the web layer and fans kept running).
- stalled:      uptime did not advance for `--polls` rows (a frozen miner process that still answers).
- not_hashing:  the 20 s hashrate was zero for `--polls` rows while the API answered.
- restarted:    uptime went backwards (an information line, raised once, never "cleared").
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

DEFAULT_POLLS = 3          # consecutive rows; the poller writes one every 30 s, so 3 rows is 90 s
MIN_INTERVAL = 10          # seconds between reads of the CSV when looping
KINDS = ("link_down", "miner_dead", "stalled", "not_hashing")


def _num(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def read_rows(path):
    """All rows of the poll CSV as dicts, oldest first. A partial last line is ignored, never raised on."""
    with open(path, newline="") as f:
        rows = []
        for r in csv.DictReader(f):
            if r.get("ts") and r.get("box"):
                rows.append(r)
        return rows


def conditions(history, polls):
    """Which alert kinds hold for one box, from its rows (oldest first). Needs `polls` rows to say yes."""
    last = history[-polls:]
    if len(last) < polls:
        return set()
    held = set()
    if all(not r.get("ping_ms") for r in last):
        held.add("link_down")
        return held                       # a box off the LAN says nothing else
    if all(r.get("ping_ms") and not r.get("elapsed_s") for r in last):
        held.add("miner_dead")
        return held                       # no API means no uptime or hashrate to judge
    up = [_num(r.get("elapsed_s")) for r in last]
    if all(u is not None for u in up) and len(set(up)) == 1:
        held.add("stalled")
    hr = [_num(r.get("mhs_20s")) for r in last]
    if all(h is not None and h <= 0 for h in hr):
        held.add("not_hashing")
    return held


def evaluate(rows, state, polls=DEFAULT_POLLS):
    """Turn rows into events. `state` is {box: {"active": [kinds], "last_ts": str, "last_up": number}} and is
    updated in place. Only rows newer than state's last_ts count. Returns a list of (ts, box, kind, text)."""
    events = []
    boxes = {}
    for r in rows:
        boxes.setdefault(r["box"], []).append(r)
    for box, hist in boxes.items():
        st = state.setdefault(box, {"active": [], "last_ts": "", "last_up": None})
        new = [r for r in hist if r["ts"] > st["last_ts"]]
        if not new:
            continue
        # a restart is uptime going backwards between two answered rows, judged over the new rows only
        prev = st["last_up"]
        for r in new:
            up = _num(r.get("elapsed_s"))
            if up is not None:
                if prev is not None and up < prev - 1:
                    events.append((r["ts"], box, "restarted",
                                   "uptime went back from %d s to %d s" % (prev, up)))
                prev = up
        st["last_up"] = prev
        st["last_ts"] = new[-1]["ts"]
        now = conditions(hist, polls)
        before = set(st["active"])
        ts = new[-1]["ts"]
        for kind in KINDS:
            if kind in now and kind not in before:
                events.append((ts, box, kind, "started"))
            if kind in before and kind not in now:
                events.append((ts, box, kind, "cleared"))
        st["active"] = [k for k in KINDS if k in now]
    return events


def format_event(ev):
    ts, box, kind, text = ev
    return "%s %s %s: %s" % (ts, box, kind, text)


def toast(message):
    """A local Windows notification. No network. A failure is swallowed: the log line is the record."""
    if os.name != "nt":
        return
    script = (
        "Add-Type -AssemblyName System.Windows.Forms;"
        "$n=New-Object System.Windows.Forms.NotifyIcon;"
        "$n.Icon=[System.Drawing.SystemIcons]::Warning;$n.Visible=$true;"
        "$n.ShowBalloonTip(15000,'HS-BOX',$env:HS_ALERT_TEXT,'Warning');Start-Sleep -Seconds 16;$n.Dispose()"
    )
    env = dict(os.environ, HS_ALERT_TEXT=message)
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                         env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def load_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    tmp = str(path) + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, path)


def run_once(csv_path, log_path, state_path, polls, use_toast):
    rows = read_rows(csv_path)
    state = load_state(state_path)
    events = evaluate(rows, state, polls)
    if events:
        with open(log_path, "a") as f:
            for ev in events:
                f.write(format_event(ev) + "\n")
        for ev in events:
            if ev[3] == "started" or ev[2] == "restarted":
                if use_toast:
                    toast(format_event(ev))
    save_state(state_path, state)
    return events


def main(argv=None):
    p = argparse.ArgumentParser(prog="hs_alert", description="Read-only alerts from the HS-BOX poll log.")
    p.add_argument("--csv", required=True, help="the poller's hswatch.csv")
    p.add_argument("--log", help="alert log (default: hswatch-alerts.log beside the CSV)")
    p.add_argument("--state", help="state file (default: hswatch-alerts.state beside the CSV)")
    p.add_argument("--polls", type=int, default=DEFAULT_POLLS, help="consecutive rows before an alert (default 3)")
    p.add_argument("--interval", type=int, default=30, help="seconds between reads when looping (min 10)")
    p.add_argument("--once", action="store_true", help="read once and exit")
    p.add_argument("--toast", action="store_true", help="also show a local Windows notification")
    a = p.parse_args(argv)
    if a.polls < 2:
        p.error("--polls must be at least 2")
    csv_path = Path(a.csv)
    log_path = Path(a.log) if a.log else csv_path.with_name("hswatch-alerts.log")
    state_path = Path(a.state) if a.state else csv_path.with_name("hswatch-alerts.state")
    while True:
        for ev in run_once(csv_path, log_path, state_path, a.polls, a.toast):
            print(format_event(ev), flush=True)
        if a.once:
            return 0
        time.sleep(max(MIN_INTERVAL, a.interval))


if __name__ == "__main__":
    sys.exit(main())
