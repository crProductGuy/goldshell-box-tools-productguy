"""tools/hs_alert.py on synthetic poll rows. No miner, no network, no real clock.

Each GB-484 finding from the security review has a test here. Run this module on its own:
python -m unittest -v tests.test_hs_alert
"""
import ast
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from tools import hs_alert

HEADER = "ts,box,ping_ms,http_status,elapsed_s,hw_errors,mhs_av,mhs_20s\n"
T0 = datetime(2026, 12, 17, 3, 0, 0)
NOW = T0 + timedelta(minutes=3)


def line(i, box="hs1", ping="5", http="200", up=None, errs="0", av="500000", hr="500000"):
    ts = (T0 + timedelta(seconds=30 * i)).isoformat()
    up = str(1000 + 30 * i) if up is None else up
    return ",".join((ts, box, ping, http, up, errs, av, hr)) + "\n"


def healthy(n, box="hs1"):
    return [line(i, box) for i in range(n)]


def dead(a, b, box="hs1", **kw):
    return [line(i, box, up="", errs="", av="", hr="", **kw) for i in range(a, b)]


def rows_of(lines, now=NOW):
    return hs_alert.parse_rows("".join(lines), now)[0]


def evaluate(lines, state=None, now=None, polls=3):
    state = state if state is not None else hs_alert._fresh_state()
    return hs_alert.evaluate(rows_of(lines, now or NOW), state, now or NOW, polls), state


def kinds(events):
    return [(e[1], e[2], e[3]) if e[2] != "restarted" else (e[1], e[2]) for e in events]


class ConditionsTests(unittest.TestCase):
    def cond(self, lines, polls=3):
        return hs_alert.conditions(rows_of(lines), polls)

    def test_healthy_box_raises_nothing(self):
        self.assertEqual(self.cond(healthy(6)), set())

    def test_needs_the_full_run_of_rows(self):
        self.assertEqual(self.cond([line(0, ping=""), line(1, ping="")]), set())

    def test_link_down_after_three_silent_pings(self):
        h = healthy(2) + [line(i, ping="", http="err", up="", hr="") for i in range(2, 5)]
        self.assertEqual(self.cond(h), {"link_down"})

    def test_miner_dead_is_pinging_with_no_uptime(self):
        self.assertEqual(self.cond(healthy(2) + dead(2, 5)), {"miner_dead"})

    def test_stalled_is_uptime_that_does_not_advance(self):
        self.assertEqual(self.cond([line(i, up="4000") for i in range(3)]), {"stalled"})

    def test_not_hashing_is_zero_20s_hashrate(self):
        self.assertEqual(self.cond([line(i, hr="0") for i in range(3)]), {"not_hashing"})

    def test_one_bad_row_is_not_enough(self):
        h = healthy(3) + [line(3, ping="", up="", hr="")] + healthy(6)[4:]
        self.assertEqual(self.cond(h), set())

    def test_nan_inf_and_words_in_uptime_count_as_dead(self):
        for bad in ("nan", "inf", "-inf", "n/a", "error"):
            h = healthy(2) + [line(i, up=bad) for i in range(2, 5)]
            self.assertEqual(self.cond(h), {"miner_dead"}, bad)


class EvaluateTests(unittest.TestCase):
    def test_alert_is_raised_once_not_every_poll(self):
        ev, state = evaluate(healthy(2) + dead(2, 5))
        self.assertEqual(kinds(ev), [("hs1", "miner_dead", "started")])
        ev2, _ = evaluate(healthy(2) + dead(2, 9), state)
        self.assertEqual(ev2, [])

    def test_clears_when_the_box_comes_back(self):
        _, state = evaluate(healthy(2) + [line(i, ping="", up="", hr="") for i in range(2, 5)])
        back = healthy(2) + [line(i, ping="", up="", hr="") for i in range(2, 5)] + [line(i) for i in range(5, 8)]
        ev, _ = evaluate(back, state)
        self.assertIn(("hs1", "link_down", "cleared"), kinds(ev))

    def test_restart_is_uptime_going_backwards_and_raised_once(self):
        first = [line(i, up=str(5000 + 30 * i)) for i in range(4)]
        _, state = evaluate(first)
        more = first + [line(4, up="40"), line(5, up="70")]
        ev, _ = evaluate(more, state)
        self.assertEqual([e[2] for e in ev], ["restarted"])
        ev2, _ = evaluate(more + [line(6, up="100")], state)
        self.assertEqual(ev2, [])

    def test_two_boxes_are_judged_separately(self):
        ev, _ = evaluate(healthy(5, "hs2") + dead(0, 5, "hs1"))
        self.assertEqual(kinds(ev), [("hs1", "miner_dead", "started")])

    def test_a_box_that_is_current_and_healthy_in_the_same_file_stays_quiet(self):
        ev, _ = evaluate(healthy(60) + healthy(60, "hs2"), now=T0 + timedelta(minutes=29, seconds=30))
        self.assertEqual(ev, [])


class HighFindingTests(unittest.TestCase):
    """GB-484 findings 1 to 3."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.csv, self.log, self.state = self.d / "w.csv", self.d / "a.log", self.d / "a.state"

    def run_once(self, now=NOW):
        return hs_alert.run_once(self.csv, self.log, self.state, 3, False, 5, now)

    def test_finding_1_missing_csv_is_an_error_the_loop_survives(self):
        with self.assertRaises(OSError):
            self.run_once()
        self.assertEqual(hs_alert.main(["--csv", str(self.csv), "--log", str(self.log), "--once"]), 1)
        self.assertIn("watcher_error", self.log.read_text())

    def test_finding_1_a_bad_byte_in_the_csv_does_not_crash(self):
        self.csv.write_bytes(HEADER.encode() + b"\x81\xff,junk\n" + "".join(healthy(4)).encode())
        self.run_once()

    def test_finding_1_inf_uptime_never_reaches_a_format(self):
        lines = [line(0, up="5000"), line(1, up="inf"), line(2, up="40")]
        self.csv.write_text(HEADER + "".join(lines))
        self.run_once()

    def test_finding_1_state_files_of_the_wrong_shape_are_replaced(self):
        self.csv.write_text(HEADER + "".join(healthy(4)))
        for bad in ("[]", "null", "5", '{"boxes": []}', '{"boxes": {"hs1": 5}}', '{"boxes": {"hs1": {"active": "x"}}}',
                    '{"boxes": {"hs1": {"active": [], "last_ts": 7, "last_up": null}}}', "{not json"):
            self.state.write_text(bad)
            self.run_once()
            json.loads(self.state.read_text())          # rewritten as valid JSON

    def test_finding_1_a_state_path_that_is_a_directory_is_an_error_not_a_crash_of_the_loop(self):
        self.csv.write_text(HEADER + "".join(healthy(4)))
        self.state.mkdir()
        self.assertEqual(hs_alert.main(["--csv", str(self.csv), "--state", str(self.state), "--log", str(self.log),
                                        "--once"]), 1)

    def test_finding_2_a_bom_does_not_blind_it(self):
        self.csv.write_bytes(b"\xef\xbb\xbf" + (HEADER + "".join(healthy(2) + dead(2, 5))).encode())
        ev = self.run_once()
        self.assertIn(("hs1", "miner_dead", "started"), kinds(ev))

    def test_finding_2_a_changed_header_does_not_blind_it(self):
        self.csv.write_text("when,who,a,b,c,d,e,f\n" + "".join(healthy(2) + dead(2, 5)))
        ev = self.run_once()
        self.assertIn(("hs1", "miner_dead", "started"), kinds(ev))

    def test_finding_2_a_file_with_lines_but_no_valid_row_raises_csv_unreadable_then_clears(self):
        self.csv.write_text("a,b,c\nthis is not a poll log\n")
        self.assertIn(("csv", "csv_unreadable", "started"), kinds(self.run_once()))
        self.assertEqual(self.run_once(), [])
        self.csv.write_text(HEADER + "".join(healthy(4)))
        self.assertIn(("csv", "csv_unreadable", "cleared"), kinds(self.run_once()))

    def test_finding_2_a_header_only_file_is_not_unreadable(self):
        self.csv.write_text(HEADER)
        self.assertEqual(self.run_once(), [])

    def test_finding_3_a_silent_poller_raises_and_clears(self):
        self.csv.write_text(HEADER + "".join(healthy(4)))
        self.run_once(T0 + timedelta(minutes=2))
        ev = self.run_once(T0 + timedelta(minutes=12))
        self.assertEqual(kinds(ev), [("hs1", "poller_silent", "started")])
        self.assertEqual(self.run_once(T0 + timedelta(minutes=20)), [])
        self.csv.write_text(HEADER + "".join(healthy(4) + [line(i) for i in range(40, 44)]))
        ev = self.run_once(T0 + timedelta(minutes=22))
        self.assertIn(("hs1", "poller_silent", "cleared"), kinds(ev))

    def test_finding_3_a_box_that_vanishes_from_the_file_goes_silent_not_forever_active(self):
        self.csv.write_text(HEADER + "".join(healthy(4) + healthy(4, "hs2")))
        self.run_once(T0 + timedelta(minutes=2))
        self.csv.write_text(HEADER + "".join([line(i, "hs2") for i in range(4, 40)]))
        ev = self.run_once(T0 + timedelta(minutes=20))
        self.assertIn(("hs1", "poller_silent", "started"), kinds(ev))

    def test_finding_3_an_empty_file_after_a_run_goes_silent(self):
        self.csv.write_text(HEADER + "".join(healthy(4)))
        self.run_once(T0 + timedelta(minutes=2))
        self.csv.write_text("")
        ev = self.run_once(T0 + timedelta(minutes=20))
        self.assertEqual(kinds(ev), [("hs1", "poller_silent", "started")])

    def test_finding_3_the_state_carries_a_heartbeat(self):
        self.csv.write_text(HEADER + "".join(healthy(4)))
        self.run_once()
        self.assertEqual(json.loads(self.state.read_text())["meta"]["checked_at"], hs_alert._iso(NOW))


class MediumFindingTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.csv, self.log, self.state = self.d / "w.csv", self.d / "a.log", self.d / "a.state"

    def run_once(self, now=NOW, toast=False):
        return hs_alert.run_once(self.csv, self.log, self.state, 3, toast, 5, now)

    def test_log_injection_a_newline_in_the_box_name_forges_nothing(self):
        evil = ('2026-12-17T03:00:00,"hs1\n2026-12-17T03:00:30 hs9 link_down: started",5,200,1000,0,1,1\n')
        self.csv.write_text(HEADER + evil + "".join(healthy(2) + dead(2, 5)))
        self.run_once()
        text = self.log.read_text()
        self.assertNotIn("hs9", text)
        self.assertEqual(len(text.splitlines()), 1)

    def test_control_characters_are_stripped_from_what_is_written_and_shown(self):
        self.assertNotIn("\n", hs_alert.format_event(("2026\n", "a\x00b\r", "k\x1b", "t\x7f")))
        self.assertEqual(len(hs_alert.clean("x" * 500)), hs_alert.MAX_FIELD)

    def test_nul_in_a_box_name_does_not_crash_and_the_state_is_saved_before_the_toast(self):
        self.csv.write_text(HEADER + "".join(line(i, "h\x00s") for i in range(5)).replace("5,200", ",err"))
        order = []
        with mock.patch.object(hs_alert, "toast", side_effect=lambda m: order.append(("toast", self.state.exists()))):
            self.run_once(toast=True)
        self.assertTrue(self.state.exists())
        self.assertTrue(all(saved for _, saved in order))

    def test_toast_swallows_every_error(self):
        with mock.patch.object(hs_alert.subprocess, "Popen", side_effect=ValueError("embedded null character")):
            hs_alert.toast("x")
        with mock.patch.object(hs_alert.os, "name", "nt"), \
                mock.patch.object(hs_alert.subprocess, "Popen", side_effect=ValueError("x")):
            hs_alert.toast("a\x00b")

    def test_toast_text_goes_through_the_environment_never_the_command_line(self):
        with mock.patch.object(hs_alert.os, "name", "nt"), mock.patch.object(hs_alert.subprocess, "Popen") as p:
            hs_alert.toast('x\'"; $(calc) `id` & | \n')
        argv, env = p.call_args[0][0], p.call_args[1]["env"]
        self.assertNotIn("calc", " ".join(argv))
        self.assertIn("calc", env["HS_ALERT_TEXT"])
        self.assertNotIn("\n", env["HS_ALERT_TEXT"])
        self.assertTrue(argv[0].lower().endswith("powershell.exe") and os.path.isabs(argv[0]))

    def test_replay_a_fresh_state_does_not_replay_old_restarts(self):
        lines = []
        for k in range(5):
            lines += [line(2 * k * 4 + j, up=str(1000 * (5 - k) + 30 * j)) for j in range(4)]
        lines += healthy(0)
        self.csv.write_text(HEADER + "".join(lines))
        ev = self.run_once(T0 + timedelta(minutes=20))
        self.assertEqual([e for e in ev if e[2] == "restarted"], [])

    def test_replay_a_lost_state_after_a_fault_reports_the_fault_once_not_the_history(self):
        self.csv.write_text(HEADER + "".join(healthy(2) + dead(2, 5)))
        first = self.run_once()
        self.state.unlink()
        again = self.run_once()
        self.assertEqual(kinds(first), kinds(again))

    def test_toast_storm_is_capped(self):
        many = [("t", "hs%d" % i, "link_down", "started") for i in range(10)]
        with mock.patch.object(hs_alert, "evaluate", return_value=many), \
                mock.patch.object(hs_alert, "toast") as t:
            self.csv.write_text(HEADER + "".join(healthy(2)))
            self.run_once(toast=True)
        self.assertEqual(t.call_count, hs_alert.MAX_TOASTS_PER_RUN + 1)

    def test_timestamps_are_parsed_so_a_junk_ts_cannot_blind_a_box(self):
        junk = "zzz,hs1,5,200,1,0,1,1\nts,box,a,b,c,d,e,f\n9999-01-01T00:00:00,hs1,5,200,1,0,1,1\n"
        self.csv.write_text(HEADER + junk + "".join(healthy(2) + dead(2, 5)))
        self.assertIn(("hs1", "miner_dead", "started"), kinds(self.run_once()))

    def test_a_partial_last_line_is_never_read_as_data(self):
        self.csv.write_text(HEADER + "".join([line(i, up=str(5000 + 30 * i)) for i in range(4)]))
        self.run_once()
        self.csv.write_text(HEADER + "".join([line(i, up=str(5000 + 30 * i)) for i in range(4)])
                            + line(4, up="5120")[:-14])   # cut inside the row, no newline yet
        self.assertEqual(self.run_once(), [])

    def test_a_short_complete_row_is_dropped(self):
        rows = rows_of(["2026-12-17T03:00:00,hs1,5,200,1\n"] + healthy(2))
        self.assertEqual(len(rows), 2)

    def test_a_clock_step_backwards_hides_old_rows_not_new_ones(self):
        self.csv.write_text(HEADER + "".join(healthy(4)))
        self.run_once()
        self.csv.write_text(HEADER + "".join(healthy(4) + dead(10, 14)))
        self.assertIn(("hs1", "miner_dead", "started"), kinds(self.run_once()))

    def test_the_box_count_is_capped(self):
        text = "".join(line(0, "b%d" % i) for i in range(hs_alert.MAX_BOXES + 40))
        self.csv.write_text(HEADER + text)
        self.run_once()
        self.assertLessEqual(len(json.loads(self.state.read_text())["boxes"]), hs_alert.MAX_BOXES)


class LowFindingTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.csv = self.d / "w.csv"
        self.csv.write_text(HEADER + "".join(healthy(4)))

    def test_state_or_log_pointing_at_the_csv_is_refused_and_the_csv_is_untouched(self):
        before = self.csv.read_bytes()
        for flag in ("--state", "--log"):
            with self.assertRaises(SystemExit):
                hs_alert.main(["--csv", str(self.csv), flag, str(self.csv), "--once"])
        self.assertEqual(self.csv.read_bytes(), before)

    def test_log_and_state_must_differ(self):
        with self.assertRaises(SystemExit):
            hs_alert.main(["--csv", str(self.csv), "--log", str(self.d / "x"), "--state", str(self.d / "x"),
                           "--once"])

    def test_a_symbolic_link_is_refused(self):
        link = self.d / "log"
        try:
            os.symlink(self.d / "elsewhere", link)
        except (OSError, NotImplementedError):
            self.skipTest("this account cannot make symbolic links")
        with self.assertRaises(SystemExit):
            hs_alert.main(["--csv", str(self.csv), "--log", str(link), "--once"])

    def test_the_tail_read_is_bounded_and_drops_the_cut_first_line(self):
        big = self.d / "big.csv"
        big.write_text(HEADER + "".join(healthy(8000)))
        self.assertLessEqual(len(hs_alert.read_tail(big).encode()), hs_alert.TAIL_BYTES)
        first = hs_alert.read_tail(big).splitlines()[0]
        self.assertEqual(len(first.split(",")), hs_alert.COLUMNS)

    def test_polls_and_stale_minutes_below_the_floor_are_refused(self):
        for args in (["--polls", "1"], ["--stale-minutes", "1"]):
            with self.assertRaises(SystemExit):
                hs_alert.main(["--csv", str(self.csv), "--once"] + args)

    def test_a_healthy_log_raises_nothing_and_leaves_the_csv_alone(self):
        self.csv.write_text(HEADER + "".join(healthy(12) + healthy(12, "hs2")))
        before = (self.csv.stat().st_mtime_ns, self.csv.read_bytes())
        log, state = self.d / "a.log", self.d / "a.state"
        self.assertEqual(hs_alert.run_once(self.csv, log, state, 3, False, 5, T0 + timedelta(minutes=6)), [])
        self.assertFalse(log.exists())
        self.assertEqual((self.csv.stat().st_mtime_ns, self.csv.read_bytes()), before)


class SafetyTests(unittest.TestCase):
    """The watcher reads a file and shows a local toast. It must not gain a network or a power reach."""

    BANNED = {"socket", "urllib", "http", "ssl", "requests", "ftplib", "smtplib", "telnetlib", "asyncio", "gbox"}

    def test_no_network_or_power_module_is_imported_in_any_form(self):
        tree = ast.parse(Path(hs_alert.__file__).read_text())
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                found.add((node.module or "").split(".")[0])
            elif isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("__import__", "exec", "eval"):
                self.fail("dynamic import or eval")
        self.assertEqual(found & self.BANNED, set(), found)

    def test_the_only_child_process_is_powershell_for_the_toast(self):
        tree = ast.parse(Path(hs_alert.__file__).read_text())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") in
                 ("Popen", "run", "call", "check_output", "system")]
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
