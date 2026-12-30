"""Browse warmup must not park gunicorn threads.

Local cold boot on 1 worker × 4 gthreads: /health stayed under 0.7s while
browse caches built, then a probe that also requested /api/units and
/api/characters stalled /health, CSS, and HTML for ~22s. The list handlers
were waiting on the browse-cache Event for up to 90s.
"""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_PY = ROOT / "app.py"
COLLECTIONS_JS = ROOT / "static" / "js" / "collections.js"
APP_JS = ROOT / "static" / "js" / "app.js"
SPI_JS = ROOT / "static" / "js" / "sp_investment.js"
MLS_JS = ROOT / "static" / "js" / "ml_sim.js"


class TestBrowseWarmingGuardSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = APP_PY.read_text(encoding="utf-8")
        cls.collections = COLLECTIONS_JS.read_text(encoding="utf-8")
        cls.app_js = APP_JS.read_text(encoding="utf-8")
        cls.spi = SPI_JS.read_text(encoding="utf-8")
        cls.mls = MLS_JS.read_text(encoding="utf-8")

    def test_guard_does_not_wait_on_browse_event(self):
        start = self.app.index("def _browse_list_warming_guard(")
        end = self.app.index("\ndef _unit_qualifies_as_transform_partner(", start)
        chunk = self.app[start:end]
        self.assertNotIn("_BROWSE_LIST_CACHE_READY.wait", chunk)
        self.assertIn("'warming_up'", chunk)
        self.assertIn("retry_after", chunk)

    def test_browse_client_retries_warming_up(self):
        self.assertIn("async function fetchJsonWithWarmupRetry(", self.app_js)
        self.assertIn("async function waitForBrowseReady(", self.app_js)
        self.assertIn("d.error==='warming_up'", self.app_js)

    def test_collections_catalog_retries_warming_up_long_enough_for_boot(self):
        self.assertIn("warming_up", self.collections)
        self.assertIn("(Date.now() - t0) < 90000", self.collections)
        self.assertIn("/api/collections/catalog", self.collections)

    def test_spi_and_mls_list_fetches_retry_warming_up(self):
        self.assertIn("async function fetchListJsonWarm(", self.spi)
        self.assertIn("warming_up", self.spi)
        self.assertIn("Date.now() - t0 < 90000", self.spi)
        self.assertIn("function fetchWarmResponse(", self.mls)
        self.assertIn("warming_up", self.mls)
        self.assertIn("(Date.now() - t0) < 90000", self.mls)

    def test_calculator_and_team_builder_list_paging_retries_warming_up(self):
        start = self.app_js.index("async function _dcFetchAllListRows(")
        end = self.app_js.index("const _ggenSupporterDetailCache", start)
        chunk = self.app_js[start:end]
        self.assertIn("fetchJsonWithWarmupRetry", chunk)
        self.assertNotIn("await fetch(`${base}", chunk)
        dc = self.app_js.index("async function _dcDoPickerSearch(")
        dc_end = self.app_js.index("function renderDcPickerList(", dc)
        dc_chunk = self.app_js[dc:dc_end]
        self.assertIn("warming_up", dc_chunk)
        self.assertIn("(Date.now()-warmT0)<90000", dc_chunk)


if __name__ == "__main__":
    unittest.main()
