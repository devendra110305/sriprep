"""Pure offline unit tests for SriPrep Learning & Readiness Dashboard and Judge Stack metadata."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from PIL import Image

import dashboard_ui as dui
import sarvam_pipeline as sp


class TestDashboardMetrics(unittest.TestCase):
    def _sample_courses(self) -> list[dict]:
        return [
            {"id": "python-foundations", "title": "Python Programming Foundations", "category": "Programming", "days": [{"day": i} for i in range(1, 8)]},
            {"id": "sql-dbms", "title": "SQL & DBMS Interview Mastery", "category": "Databases", "days": [{"day": i} for i in range(1, 8)]},
        ]

    def test_empty_guest_demo_returns_zero_state_and_no_fake_deltas(self) -> None:
        m = dui.compute_dashboard_metrics(
            sessions=[],
            courses=self._sample_courses(),
            progress_by_course={},
            active_language="Telugu",
            live_history=[],
        )
        self.assertFalse(m["has_data"])
        self.assertEqual(m["completed_course_days"], 0)
        self.assertEqual(m["total_course_days"], 14)
        self.assertEqual(m["course_pct"], 0.0)
        self.assertEqual(m["practice_runs"], 0)
        self.assertIsNone(m["avg_readiness"])
        self.assertIsNone(m["best_score"])
        self.assertIsNone(m["score_delta"])
        self.assertEqual(m["active_streak"], 0)
        self.assertEqual(m["trend_rows"], [])
        self.assertEqual(m["recent_activity"], [])
        parsed = json.loads(m["export_json"])
        self.assertEqual(parsed["kpis"]["practice_runs"], 0)
        self.assertIn("Date (UTC),Track / Topic", m["export_csv"])

    def test_populated_sessions_compute_real_averages_deltas_and_filters(self) -> None:
        now = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
        sessions = [
            {
                "session_id": "s1",
                "course_id": "python-foundations",
                "day_number": 1,
                "mode": "course_day",
                "language_code": "te-IN",
                "question_prompt": "Explain list vs tuple",
                "overall_score": 60.0,
                "factual_accuracy": 65.0,
                "readiness_score": 60.0,
                "passed": 1,
                "created_at": (now - timedelta(days=10)).isoformat(),
            },
            {
                "session_id": "s2",
                "course_id": "sql-dbms",
                "day_number": 1,
                "mode": "course_day",
                "language_code": "en-IN",
                "question_prompt": "INNER JOIN vs LEFT JOIN",
                "overall_score": 72.0,
                "factual_accuracy": 75.0,
                "readiness_score": 72.0,
                "passed": 1,
                "created_at": (now - timedelta(days=1)).isoformat(),
            },
            {
                "session_id": "s3",
                "course_id": "sql-dbms",
                "day_number": 2,
                "mode": "course_day",
                "language_code": "en-IN",
                "question_prompt": "Explain 3NF normalization",
                "overall_score": 84.0,
                "factual_accuracy": 88.0,
                "readiness_score": 84.0,
                "passed": 1,
                "created_at": now.isoformat(),
            },
        ]
        progress = {
            "python-foundations": {"completed_days": 1},
            "sql-dbms": {"completed_days": 2},
        }
        m_all = dui.compute_dashboard_metrics(
            sessions=sessions,
            courses=self._sample_courses(),
            progress_by_course=progress,
            active_language="English",
            now_utc=now,
        )
        self.assertTrue(m_all["has_data"])
        self.assertEqual(m_all["completed_course_days"], 3)
        self.assertEqual(m_all["practice_runs"], 3)
        self.assertEqual(m_all["avg_readiness"], 72.0)
        self.assertEqual(m_all["best_score"], 84.0)
        self.assertEqual(m_all["score_delta"], 12.0)
        self.assertEqual(m_all["active_streak"], 2)
        self.assertEqual(len(m_all["trend_rows"]), 3)
        self.assertEqual(len(m_all["recent_activity"]), 3)

        # Last 7 Days filter excludes s1 (10 days ago)
        m_7d = dui.compute_dashboard_metrics(
            sessions=sessions,
            courses=self._sample_courses(),
            progress_by_course=progress,
            window_filter="Last 7 Days",
            now_utc=now,
        )
        self.assertEqual(m_7d["practice_runs"], 2)
        self.assertEqual(m_7d["avg_readiness"], 78.0)

        # Single-point course filter must NOT invent a delta
        m_py = dui.compute_dashboard_metrics(
            sessions=sessions,
            courses=self._sample_courses(),
            progress_by_course=progress,
            course_filter="Python Programming Foundations",
            now_utc=now,
        )
        self.assertEqual(m_py["practice_runs"], 1)
        self.assertIsNone(m_py["score_delta"])
        self.assertNotIn("secret", m_all["export_json"].lower())

    def test_judge_stack_lists_nine_products_without_leaking_secrets(self) -> None:
        fake_secrets = {
            "SARVAM_API_KEY": "sk_test_never_expose_me_12345",
            "SARVAM_MANAGED_AGENT_ID": "agt_secret_id_98765",
        }
        with patch.dict("os.environ", {}, clear=True):
            rows = dui.get_verified_sarvam_stack_status(secrets=fake_secrets)
        self.assertEqual(len(rows), 9)
        serialized = repr(rows)
        self.assertNotIn("sk_test_never_expose_me_12345", serialized)
        self.assertNotIn("agt_secret_id_98765", serialized)
        by_name = {r["name"]: r["status_label"] for r in rows}
        self.assertEqual(by_name["Sarvam 105B / Conversations"], "Configured")
        self.assertEqual(by_name["Sarvam Managed Agents (Cowork)"], "Configured")
        self.assertEqual(by_name["Voice Agents (Samvaad)"], "Not set")

    def test_pwa_icons_dimensions_and_public_url_default(self) -> None:
        root = Path(__file__).resolve().parent.parent
        man = json.loads((root / "pwa" / "manifest.json").read_text(encoding="utf-8"))
        for item in man["icons"]:
            p = root / "pwa" / item["src"]
            self.assertTrue(p.is_file())
            if item["sizes"] != "any":
                ew, eh = (int(x) for x in item["sizes"].split("x"))
                with Image.open(p) as im:
                    self.assertEqual(im.size, (ew, eh))
        app_txt = (root / "app.py").read_text(encoding="utf-8")
        self.assertIn("iPhone / iPad (Safari)", app_txt)
        self.assertIn("no `.exe` or `.apk`", app_txt)
        with patch.dict("os.environ", {}, clear=True), patch.object(sp, "_safe_secret", return_value=None):
            self.assertEqual(sp.get_public_app_url(), "https://sriprep.streamlit.app/")

    def test_multilingual_edge_cases_and_config_toml_tokens(self) -> None:
        import tomllib

        root = Path(__file__).resolve().parent.parent
        cfg = tomllib.loads((root / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(cfg["theme"]["backgroundColor"], "#090D16")
        self.assertEqual(cfg["theme"]["secondaryBackgroundColor"], "#111827")
        self.assertEqual(cfg["theme"]["primaryColor"], "#EA580C")
        self.assertEqual(cfg["theme"]["textColor"], "#F8FAFC")

        # Mixed-language rows (te-IN, hi-IN, ta-IN, od-IN, en-IN), long topic, missing score/ts
        sessions = [
            {"session_id": "m1", "course_id": "sql-dbms", "mode": "live_viva", "language_code": "te-IN", "question_prompt": "ACID లావాదేవీలు మరియు ISOLATION levels — " * 3, "overall_score": None, "readiness_score": None, "created_at": ""},
            {"session_id": "m2", "course_id": "python-foundations", "mode": "sprint", "language_code": "hi-IN", "question_prompt": "लिस्ट बनाम टपल, CSV, \"quotes\" & <tag>", "overall_score": 74.0, "readiness_score": 74.0, "created_at": "2026-12-28T10:00:00+00:00"},
            {"session_id": "m3", "course_id": "sql-dbms", "mode": "cowork", "language_code": "od-IN", "question_prompt": "B+ Tree Indexing (Odia)", "overall_score": 82.0, "readiness_score": 82.0, "created_at": "2026-12-29T09:00:00+00:00"},
            {"session_id": "m4", "course_id": "sql-dbms", "mode": "course_day", "language_code": "ta-IN", "question_prompt": "JOINs விளக்கம்", "overall_score": 88.0, "readiness_score": 88.0, "created_at": "2026-12-29T10:00:00+00:00"},
        ]
        m = dui.compute_dashboard_metrics(
            sessions=sessions,
            courses=self._sample_courses(),
            progress_by_course={"sql-dbms": {"days_completed": 2}},
            active_language="Odia",
        )
        self.assertEqual(m["practice_runs"], 4)
        self.assertEqual(m["completed_course_days"], 2)
        # Missing score shows '—' cleanly in activity table
        self.assertTrue(any(r["Score"] == "—" for r in m["recent_activity"]))
        # CSV/JSON properly escaped (round-trip valid)
        parsed = json.loads(m["export_json"])
        self.assertEqual(parsed["kpis"]["practice_runs"], 4)
        self.assertIn('""quotes""', m["export_csv"])


if __name__ == "__main__":
    unittest.main()
