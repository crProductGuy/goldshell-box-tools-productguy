"""tools/hs_alert.py on synthetic poll rows. No miner, no network, no clock.

Run this module on its own: python -m unittest -v tests.test_hs_alert
"""
import os
import re
import tempfile
import unittest
from pathlib import Path

from tools import hs_alert

HEADER = "ts,box,ping_ms,http_status,elapsed_s,hw_errors,mhs_av,mhs_20s\n"


def row(i, box="hs1", ping="5", http="200", up=None, errs="0", av="500000", hr="500000"):
    ts = "2026-12-16T23:%02d:%02d" % (i // 2, (i % 2) * 30)
    up = str(1000 + 30 * i) if up is None else up
    return {"ts": ts, "box": box, "ping_ms": ping, "http_status": http, "elapsed_s": up,
            "hw_errors": errs, "mhs_av": av, "mhs_20s": hr}


def healthy(n, box="hs1"):
    return [row(i, box) for i in range(n)]


class ConditionsTests(unittest.TestCase):
    def test_healthy_box_raises_nothing(self):
        self.assertEqual(hs_alert.conditions(healthy(6), 3), set())

    def test_needs_the_full_run_of_rows(self):
        h = [row(0, ping=""), row(1, ping="")]
        self.assertEqual(hs_alert.conditions(h, 3), set())

    def test_link_down_after_three_silent_pings(self):
        h = healthy(2) + [row(i, ping="", http="err", up="", hr="") for i in range(2, 5)]
        self.assertEqual(hs_alert.conditions(h, 3), {"link_down"})

    def test_miner_dead_is_pinging_with_no_uptime(self):
        # the 12-15 signature of HS-BOX #1: web layer and fans alive, miner API refusing
        h = healthy(2) + [row(i, up="", errs="", av="", hr="") for i in range(2, 5)]
        self.assertEqual(hs_alert.conditions(h, 3), {"miner_dead"})

    def test_stalled_is_uptime_that_does_not_advance(self):
        h = [row(i, up="4000") for i in range(3)]
        self.assertEqual(hs_alert.conditions(h, 3), {"stalled"})

    def test_not_hashing_is_zero_20s_hashrate(self):
        h = [row(i, hr="0") for i in range(3)]
        self.assertEqual(hs_alert.conditions(h, 3), {"not_hashing"})

    def test_one_bad_row_is_not_enough(self):
        h = healthy(3) + [row(3, ping="", up="", hr="")] + healthy(5)[4:]
        self.assertEqual(hs_alert.conditions(h, 3), set())

    def test_two_boxes_are_judged_separately(self):
        rows = healthy(5, "hs2") + [row(i, "hs1", up="", hr="") for i in range(5)]
        state = {}
        ev = hs_alert.evaluate(rows, state, 3)
        self.assertEqual([(e[1], e[2]) for e in ev], [("hs1", "miner_dead")])


class EvaluateTests(unittest.TestCase):
    def test_alert_is_raised_once_not_every_poll(self):
        state = {}
        rows = healthy(2) + [row(i, up="", hr="") for i in range(2, 5)]
        first = hs_alert.evaluate(rows, state, 3)
        self.assertEqual([e[2:] for e in first], [("miner_dead", "started")])
        rows += [row(i, up="", hr="") for i in range(5, 9)]
        self.assertEqual(hs_alert.evaluate(rows, state, 3), [])

    def test_no_new_rows_means_no_events(self):
        state = {}
        rows = healthy(5)
        hs_alert.evaluate(rows, state, 3)
        self.assertEqual(hs_alert.evaluate(rows, state, 3), [])

    def test_clears_when_the_box_comes_back(self):
        state = {}
        rows = healthy(2) + [row(i, ping="", up="", hr="") for i in range(2, 5)]
        hs_alert.evaluate(rows, state, 3)
        rows += [row(i, up=str(30 * i)) for i in range(5, 8)]
        ev = hs_alert.evaluate(rows, state, 3)
        kinds = [e[2:] for e in ev]
        self.assertIn(("link_down", "cleared"), kinds)

    def test_restart_is_uptime_going_backwards(self):
        state = {}
        rows = [row(i, up=str(5000 + 30 * i)) for i in range(4)] + [row(4, up="40"), row(5, up="70")]
        ev = hs_alert.evaluate(rows, state, 3)
        self.assertEqual([e[2] for e in ev], ["restarted"])

    def test_restart_is_raised_once_across_reads(self):
        state = {}
        rows = [row(i, up=str(5000 + 30 * i)) for i in range(4)] + [row(4, up="40")]
        hs_alert.evaluate(rows, state, 3)
        rows += [row(5, up="70"), row(6, up="100")]
        self.assertEqual(hs_alert.evaluate(rows, state, 3), [])

    def test_bad_numbers_never_raise(self):
        rows = [row(i, up="n/a", hr="x") for i in range(5)]
        hs_alert.evaluate(rows, {}, 3)


class FileTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.csv = self.d / "hswatch.csv"

    def write(self, rows, extra=""):
        lines = [HEADER]
        for r in rows:
            lines.append(",".join(r[k] for k in ("ts", "box", "ping_ms", "http_status", "elapsed_s", "hw_errors",
                                                 "mhs_av", "mhs_20s")) + "\n")
        self.csv.write_text("".join(lines) + extra)

    def test_run_once_writes_the_log_and_state_and_leaves_the_csv_alone(self):
        self.write(healthy(2) + [row(i, up="", hr="") for i in range(2, 5)])
        before = (self.csv.stat().st_mtime_ns, self.csv.read_bytes())
        log, state = self.d / "a.log", self.d / "a.state"
        ev = hs_alert.run_once(self.csv, log, state, 3, False)
        self.assertEqual([e[2:] for e in ev], [("miner_dead", "started")])
        self.assertIn("hs1 miner_dead: started", log.read_text())
        self.assertTrue(state.exists())
        self.assertEqual((self.csv.stat().st_mtime_ns, self.csv.read_bytes()), before)

    def test_a_second_run_does_not_repeat_the_alert(self):
        self.write(healthy(2) + [row(i, up="", hr="") for i in range(2, 5)])
        log, state = self.d / "a.log", self.d / "a.state"
        hs_alert.run_once(self.csv, log, state, 3, False)
        hs_alert.run_once(self.csv, log, state, 3, False)
        self.assertEqual(log.read_text().count("miner_dead: started"), 1)

    def test_a_partial_last_line_is_not_an_error(self):
        self.write(healthy(4), extra="2026-12-16T23:59:30,hs1,5")
        hs_alert.run_once(self.csv, self.d / "a.log", self.d / "a.state", 3, False)

    def test_a_corrupt_state_file_starts_fresh(self):
        self.write(healthy(4))
        state = self.d / "a.state"
        state.write_text("{not json")
        hs_alert.run_once(self.csv, self.d / "a.log", state, 3, False)

    def test_a_healthy_log_raises_nothing(self):
        self.write(healthy(12, "hs1") + healthy(12, "hs2"))
        ev = hs_alert.run_once(self.csv, self.d / "a.log", self.d / "a.state", 3, False)
        self.assertEqual(ev, [])
        self.assertFalse((self.d / "a.log").exists())


class SafetyTests(unittest.TestCase):
    """The watcher reads a file and shows a local toast. It must not gain a network or a power reach."""

    def test_source_has_no_network_or_power_imports(self):
        src = Path(hs_alert.__file__).read_text()
        for word in ("import socket", "import urllib", "import http", "import ssl", "import requests",
                     "gbox.power", "gbox.plug", "from gbox"):
            self.assertNotIn(word, src, word)
        self.assertIsNone(re.search(r"\b(urlopen|create_connection|\.connect\()", src))

    def test_polls_below_two_is_refused(self):
        with self.assertRaises(SystemExit):
            hs_alert.main(["--csv", "x.csv", "--polls", "1", "--once"])


if __name__ == "__main__":
    unittest.main()
