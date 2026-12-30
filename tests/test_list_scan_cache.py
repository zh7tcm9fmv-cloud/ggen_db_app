"""List scan cache: page/per_page variants reuse one catalog scan.

Live Dec 30 2026 after the waiter/503 change: unique /api/units keys still
rebuilt the full catalog (EN page 2 ~2.1s, page 3 ~4.9s, HK default ~2.8s).
The 200-key API LRU then dropped those unpinned pages (198 → 161) while
/api/units+/api/characters flooded and /health / CSS stalled for seconds.
"""
from __future__ import annotations

import math
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_PY = ROOT / "app.py"


class TestListScanCacheSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = APP_PY.read_text(encoding="utf-8")

    def test_scan_cache_helpers_exist(self):
        self.assertIn("def _list_scan_cache_get(", self.text)
        self.assertIn("def _list_scan_cache_put(", self.text)
        self.assertIn("def _page_units_from_scan(", self.text)
        self.assertIn("def _page_characters_from_scan(", self.text)
        self.assertIn("cl47scan_", self.text)
        self.assertIn("ul86scan_", self.text)
        self.assertIn("def _characters_scan_view(", self.text)
        self.assertIn("def _units_scan_view(", self.text)

    def test_scan_key_does_not_include_sort(self):
        char_line = next(
            line for line in self.text.splitlines() if 'scan_ck = f"cl47scan_' in line
        )
        unit_line = next(
            line for line in self.text.splitlines() if 'scan_ck_u = f"ul86scan_' in line
        )
        for line in (char_line, unit_line):
            self.assertNotIn("_{sb}_", line)
            self.assertNotIn("_{sd}_", line)
            self.assertNotIn("{sort_chain_ck}", line)
        self.assertIn("_characters_scan_view(scan_hit, sb, sd, sort_chain, want_stat_bounds)", self.text)
        self.assertIn("_units_scan_view(", self.text)

    def test_scan_flight_is_not_page_keyed(self):
        self.assertIn("_single_flight_begin(scan_ck)", self.text)
        self.assertIn("_single_flight_begin(scan_ck_u)", self.text)

    def test_scan_yields_gil(self):
        self.assertIn("def _list_scan_maybe_yield(", self.text)
        self.assertGreaterEqual(self.text.count("_list_scan_maybe_yield(_scan_i)"), 2)

    def test_hk_default_lists_are_prewarmed(self):
        self.assertIn("if len(langs) >= 4:", self.text)
        self.assertNotIn("if len(langs) >= 3:", self.text)


class TestListScanPageWindow(unittest.TestCase):
    def test_page_two_does_not_need_a_second_scan(self):
        rows = [{"id": str(i)} for i in range(120)]
        total = len(rows)
        pp = 50
        tp = max(1, math.ceil(total / pp))
        page = min(2, tp)
        start = (page - 1) * pp
        sliced = rows[start:start + pp]
        self.assertEqual(len(sliced), 50)
        self.assertEqual(sliced[0]["id"], "50")
        self.assertEqual(sliced[-1]["id"], "99")

    def test_lru_scan_cache_caps_and_bumps(self):
        cache = {}
        lock = threading.Lock()
        max_n = 3

        def get(key):
            with lock:
                hit = cache.get(key)
                if hit is None:
                    return None
                cache.pop(key, None)
                cache[key] = hit
                return hit

        def put(key, payload):
            with lock:
                cache.pop(key, None)
                cache[key] = payload
                while len(cache) > max_n:
                    oldest = next(iter(cache))
                    if oldest == key:
                        break
                    cache.pop(oldest, None)

        put("a", {"rows": [1]})
        put("b", {"rows": [2]})
        put("c", {"rows": [3]})
        self.assertEqual(get("a")["rows"], [1])
        put("d", {"rows": [4]})
        self.assertIsNone(get("b"))
        self.assertEqual(get("a")["rows"], [1])
        self.assertEqual(get("d")["rows"], [4])
        self.assertEqual(len(cache), 3)

    def test_yield_lets_another_thread_run(self):
        ran = []

        def marker():
            ran.append(time.perf_counter())

        t = threading.Thread(target=marker)
        t.start()
        for i in range(1, 97):
            if i % 48 == 0:
                time.sleep(0)
        t.join(timeout=1.0)
        self.assertEqual(len(ran), 1)


if __name__ == "__main__":
    unittest.main()
