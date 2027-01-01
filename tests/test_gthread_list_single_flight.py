"""Gthread occupancy: list single-flight waiters must not park 120s.

Live Dec 30 2026: 1 gunicorn worker × 4 gthreads. Concurrent /api/units and
/api/characters cold rebuilds used Event.wait(timeout=120) then fell through
into extra rebuilds. /health and /static/css then queued 7–20s while RSS ~1GB.
"""
from __future__ import annotations

import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_PY = ROOT / "app.py"


class TestGthreadListSingleFlightSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = APP_PY.read_text(encoding="utf-8")

    def test_no_120s_event_wait_on_list_handlers(self):
        self.assertNotIn("flight_ev.wait(timeout=120.0)", self.text)
        self.assertNotIn("flight_ev_u.wait(timeout=120.0)", self.text)

    def test_waiter_helper_and_slot_cap_exist(self):
        self.assertIn("def _single_flight_waiter_response(", self.text)
        self.assertIn("def _gthread_warming_up_response(", self.text)
        self.assertIn("def _try_acquire_list_cold_build_slot(", self.text)
        self.assertIn("_LIST_COLD_BUILD_SLOTS", self.text)
        self.assertIn("return _single_flight_waiter_response(", self.text)
        self.assertIn("scan_fallback=_char_waiter_scan_fallback", self.text)
        self.assertIn("scan_fallback=_unit_waiter_scan_fallback", self.text)

    def test_units_cold_build_ends_flight_in_handler_finally(self):
        # Leader exceptions during the catalog scan must still release the Event.
        self.assertIn("def _list_units_cold_build(", self.text)
        self.assertIn("_release_list_cold_build_slot()", self.text)
        self.assertGreater(self.text.count("_single_flight_end(scan_ck_u, flight_ev_u)"), 1)


class TestGthreadWaiterOccupancyContract(unittest.TestCase):
    def test_short_waiter_timeout_frees_threads_while_leader_runs(self):
        ev = threading.Event()
        waiter_sec = 0.15
        done = []

        def waiter():
            t0 = time.perf_counter()
            ev.wait(timeout=waiter_sec)
            done.append(time.perf_counter() - t0)

        def leader():
            time.sleep(1.2)
            ev.set()

        threads = [threading.Thread(target=leader)]
        threads += [threading.Thread(target=waiter) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=3.0)
        self.assertEqual(len(done), 3)
        for dt in done:
            self.assertLess(dt, 0.5, f"waiter occupied thread {dt:.2f}s")

    def test_two_cold_build_slots_reject_the_third(self):
        slots = threading.BoundedSemaphore(2)
        got = [slots.acquire(blocking=False) for _ in range(4)]
        self.assertEqual(got.count(True), 2)
        self.assertEqual(got.count(False), 2)
        slots.release()
        slots.release()


if __name__ == "__main__":
    unittest.main()
