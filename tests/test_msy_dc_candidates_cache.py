"""MSY DC candidates must not rescore the BSP pool on every hit.

Live Dec 30 2026 after the bootstrap cache: /api/meta_synergy_dc/candidates
stayed 5.6s / 2.2s / 1.1s on the same unit. The handler only set an ETag, so
the worker rebuilt unless the browser sent If-None-Match. Unit detail uses
this path when published Best Pilots are missing.
"""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_PY = ROOT / "app.py"
MSR_PY = ROOT / "meta_synergy_rank.py"
UBP_JS = ROOT / "static" / "js" / "unit_best_pilots.js"


class TestMsyDcCandidatesCacheSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = APP_PY.read_text(encoding="utf-8")
        cls.msr = MSR_PY.read_text(encoding="utf-8")
        cls.ubp = UBP_JS.read_text(encoding="utf-8")

    def test_handler_serves_cache_before_rebuild(self):
        start = self.app.index("def api_meta_synergy_dc_candidates(")
        chunk = self.app[start:start + 2200]
        self.assertIn("try_serve_preserialized(ck, public=True, max_age=3600)", chunk)
        self.assertIn("msr.dc_candidates_payload(unit_id, kwargs)", chunk)
        self.assertLess(
            chunk.index("try_serve_preserialized(ck, public=True, max_age=3600)"),
            chunk.index("msr.dc_candidates_payload(unit_id, kwargs)"),
        )
        self.assertIn("_single_flight_begin(ck)", chunk)
        self.assertNotIn("hash(tuple(sorted(request.args.items())))", chunk)
        self.assertIn("def _msy_dc_candidates_http_cache_key(", self.app)

    def test_payload_memo_is_bounded_and_off_api_lru(self):
        self.assertIn("_MSY_DC_CAND = OrderedDict()", self.msr)
        self.assertIn("_MSY_DC_CAND_MAX", self.msr)
        start = self.msr.index("def dc_candidates_payload(")
        chunk = self.msr[start:start + 900]
        self.assertIn("_msy_dc_cand_cache_get(ck)", chunk)
        self.assertIn("_msy_dc_cand_cache_put(ck, candidates)", chunk)
        self.assertLess(
            chunk.index("_msy_dc_cand_cache_get(ck)"),
            chunk.index("dc_candidate_pilots_for_unit("),
        )
        self.assertIn("def _msy_dc_candidates_cache_key(", self.msr)
        self.assertNotIn("set_cached_response(ck, payload)", self.app[
            self.app.index("def api_meta_synergy_dc_candidates("):
            self.app.index("def api_meta_synergy_dc_candidates_batch(")
        ])

    def test_bsp_candidate_scoring_yields(self):
        start = self.msr.index("def _bsp_candidate_pilots_for_unit(")
        chunk = self.msr[start:start + 2200]
        self.assertIn("time.sleep(0)", chunk)
        self.assertIn("cheap_cache", chunk)

    def test_first_hit_reuses_unit_atk_and_skill_bonuses(self):
        self.assertIn("def _unit_atk_base(", self.msr)
        self.assertIn("_UNIT_ATK_BASE_CACHE", self.msr)
        start = self.msr.index("def _unit_atk_max(")
        chunk = self.msr[start:start + 700]
        self.assertIn("_unit_atk_base(", chunk)
        self.assertNotIn("_unit_max_lb_stat_block(", chunk)
        skill = self.msr.index("def _char_skill_bonuses(")
        skill_chunk = self.msr[skill:skill + 500]
        self.assertIn("_CHAR_SKILL_BONUS_CACHE", skill_chunk)

    def test_unit_detail_dc_fallback_retries_warming_up(self):
        self.assertIn("async function fetchDcJson(url)", self.ubp)
        self.assertIn("warm.error === 'warming_up'", self.ubp)
        self.assertIn("/api/meta_synergy_dc/candidates?unit_id=", self.ubp)
        self.assertIn("fetchDcJson(", self.ubp)
        cand = self.ubp[self.ubp.index("async function loadRankingsViaDc("):]
        self.assertIn("fetchDcJson(", cand)
        self.assertIn("/api/meta_synergy_dc/candidates?unit_id=", cand)


if __name__ == "__main__":
    unittest.main()
