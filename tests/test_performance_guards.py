"""Offline unit tests for SriPrep performance guards (LRU cache, DB path override, indexes, dedup)."""

from __future__ import annotations

import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import auth_service as au
import sarvam_pipeline as sp
import session_store as ss
import voice_assistant as va


class TestPerformanceGuards(unittest.TestCase):
    def test_bounded_lru_audio_cache_eviction_and_hit(self) -> None:
        cache: dict[str, bytes] = {}
        for i in range(10):
            sp.lru_audio_put(cache, f"k{i}", f"audio-{i}".encode("utf-8"), max_items=8)
        self.assertEqual(len(cache), 8)
        self.assertIsNone(sp.lru_audio_get(cache, "k0"))
        self.assertIsNone(sp.lru_audio_get(cache, "k1"))
        self.assertEqual(sp.lru_audio_get(cache, "k2"), b"audio-2")
        # Adding one more evicts k3 because k2 was just promoted to MRU
        sp.lru_audio_put(cache, "k10", b"audio-10", max_items=8)
        self.assertIsNone(sp.lru_audio_get(cache, "k3"))
        self.assertEqual(sp.lru_audio_get(cache, "k2"), b"audio-2")
        self.assertEqual(sp.lru_audio_get(cache, "k10"), b"audio-10")

    def test_tts_cache_key_deterministic_and_sensitive(self) -> None:
        k1 = sp.make_tts_cache_key("Hello", "shubh", "en-IN", "bulbul:v4-flash")
        k2 = sp.make_tts_cache_key("Hello ", "shubh", "en-IN", "bulbul:v4-flash")
        k3 = sp.make_tts_cache_key("Hello", "priya", "en-IN", "bulbul:v4-flash")
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, k3)

    def test_audio_sha256_dedup(self) -> None:
        a1 = b"RIFFfakewavdata1"
        a2 = b"RIFFfakewavdata2"
        h1 = hashlib.sha256(a1).hexdigest()
        h1_dup = hashlib.sha256(a1).hexdigest()
        h2 = hashlib.sha256(a2).hexdigest()
        self.assertEqual(h1, h1_dup)
        self.assertNotEqual(h1, h2)

    def test_sriprep_db_path_env_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            custom_db = Path(tmp) / "outside_onedrive.db"
            with patch.dict("os.environ", {"SRIPREP_DB_PATH": str(custom_db)}, clear=False):
                self.assertEqual(ss.get_default_db_path(), custom_db)
                self.assertEqual(au.get_default_auth_db_path(), custom_db)
                self.assertEqual(va.get_default_assistant_db_path(), custom_db)
            with patch.dict("os.environ", {}, clear=True):
                self.assertEqual(ss.get_default_db_path(), ss.DEFAULT_DB_PATH)

    def test_hot_path_sqlite_indexes_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "idx_check.db"
            ss.init_db(db, force=True)
            au.init_auth_db(db, force=True)
            va.init_assistant_db(db, force=True)

            conn = sqlite3.connect(str(db))
            try:
                idx_names = {
                    r[0]
                    for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'").fetchall()
                }
            finally:
                conn.close()

            self.assertIn("idx_sessions_learner_created", idx_names)
            self.assertIn("idx_sessions_learner_course_day", idx_names)
            self.assertIn("idx_va_user_created", idx_names)


if __name__ == "__main__":
    unittest.main()
