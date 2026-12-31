"""Sort aliases share one list cache key; 503 logs name the wait reason."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_PY = ROOT / "app.py"


def _load_helpers():
    text = APP_PY.read_text(encoding="utf-8")
    start = text.index("_LIST_SORT_FAMILY = {")
    end = text.index("def _canonical_list_dir(")
    end = text.index("\n\n", end)
    ns = {}
    exec(text[start:end], ns, ns)
    return ns


class TestListSortAliasHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = _load_helpers()
        cls.unit_sorts = {
            "name", "role", "rarity", "ATK", "DEF", "MOB", "HP", "EN", "MOV", "CP",
            "release", "CritAwaken", "CritPhysical", "CritRanged",
        }
        cls.char_sorts = {
            "name", "role", "rarity", "Ranged", "Melee", "Awaken", "Defense",
            "Reaction", "CP", "release", "Crit",
        }

    def test_unit_atk_aliases_share_atk(self):
        canon = self.ns["_canonical_list_sort"]
        for raw in ("atk", "ATK", "attack", " Attack "):
            self.assertEqual(canon(raw, self.unit_sorts), "ATK")

    def test_character_defense_alias_does_not_become_unit_def(self):
        canon = self.ns["_canonical_list_sort"]
        self.assertEqual(canon("def", self.char_sorts), "Defense")
        self.assertEqual(canon("DEF", self.unit_sorts), "DEF")
        self.assertEqual(canon("ranged", self.char_sorts), "Ranged")

    def test_dir_aliases(self):
        canon = self.ns["_canonical_list_dir"]
        self.assertEqual(canon("DESC"), "desc")
        self.assertEqual(canon("ascending"), "asc")
        self.assertEqual(canon(""), "desc")


class TestListSortAliasSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = APP_PY.read_text(encoding="utf-8")

    def test_handlers_canonicalize_before_cache_keys(self):
        self.assertIn("sb = _canonical_list_sort(request.args.get('sort', 'rarity'), _char_valid_sorts)", self.text)
        self.assertIn("sb = _canonical_list_sort(request.args.get('sort', 'rarity'), _unit_valid_sorts)", self.text)
        self.assertIn("sd = _canonical_list_dir(request.args.get('dir', 'desc'))", self.text)
        self.assertIn("content_ck = _browse_list_content_key()", self.text)
        self.assertIn("def _released_schedule_cache_fragment(", self.text)
        self.assertIn("def _normalize_master_text_bytes(", self.text)

    def test_sorted_page_is_single_flight_and_503_reasons_are_logged(self):
        self.assertIn("def _serve_sorted_list_page(", self.text)
        self.assertIn("reason='duplicate_wait_timeout'", self.text)
        self.assertIn("reason='build_limit_reached'", self.text)
        self.assertIn("lock_wait_ms=", self.text)
        self.assertIn("build_ms=", self.text)
        self.assertGreaterEqual(self.text.count("_serve_sorted_list_page("), 4)


if __name__ == "__main__":
    unittest.main()
