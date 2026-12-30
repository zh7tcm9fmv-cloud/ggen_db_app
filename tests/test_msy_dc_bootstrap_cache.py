"""MSY DC bootstrap must not rescan the catalog on every unit-detail open.

Live Dec 30 2026 after the list waiter/503 change: /health still stalled
12–14s while /api/meta_synergy_dc/bootstrap took 32–34s twice in a row.
Unit detail Best Pilots fetches bootstrap with bsp=1 just for defender tiers.
Pressure also pinned the weapon cache at 512, so each scan recomputed weapons.
"""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_PY = ROOT / "app.py"
MSR_PY = ROOT / "meta_synergy_rank.py"


class TestMsyDcBootstrapCacheSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = APP_PY.read_text(encoding="utf-8")
        cls.msr = MSR_PY.read_text(encoding="utf-8")

    def test_handler_serves_cache_before_rebuild(self):
        start = self.app.index("def api_meta_synergy_dc_bootstrap(")
        chunk = self.app[start:start + 2200]
        self.assertIn("try_serve_preserialized(ck, public=True, max_age=300)", chunk)
        self.assertIn("get_cached_response(ck)", chunk)
        self.assertIn("msr.dc_bootstrap_payload(kwargs)", chunk)
        self.assertLess(
            chunk.index("try_serve_preserialized(ck, public=True, max_age=300)"),
            chunk.index("msr.dc_bootstrap_payload(kwargs)"),
        )
        self.assertIn("_single_flight_begin(ck)", chunk)
        self.assertNotIn("hash(tuple(sorted(request.args.items())))", chunk)
        self.assertIn("def _msy_dc_bootstrap_cache_key(kwargs):", self.app)
        self.assertIn("json.dumps(kwargs or {}, sort_keys=True, default=str", self.app)
        self.assertIn("unit_q=&rank_mode=super_crit", self.app)

    def test_bsp_bootstrap_skips_rankable_scan(self):
        start = self.msr.index("def dc_bootstrap_payload(")
        chunk = self.msr[start:start + 1800]
        self.assertIn("if kwargs.get('bsp'):", chunk)
        self.assertLess(
            chunk.index("if kwargs.get('bsp'):"),
            chunk.index("_filtered_rankable_unit_ids("),
        )

    def test_rankable_ids_and_cheap_scores_are_cached(self):
        self.assertIn("_MSY_RANKABLE_IDS", self.msr)
        self.assertIn("_MSY_CHEAP_PEAK", self.msr)
        start = self.msr.index("def _msy_rankable_unit_ids(")
        chunk = self.msr[start:start + 900]
        self.assertIn("_MSY_RANKABLE_IDS.get(lc)", chunk)
        self.assertIn("time.sleep(0)", chunk)

    def test_bootstrap_prewarm_is_wired(self):
        self.assertIn("def _prewarm_msy_dc_bootstrap_caches(", self.app)
        self.assertIn("_prewarm_msy_dc_bootstrap_caches()", self.app)


if __name__ == "__main__":
    unittest.main()
