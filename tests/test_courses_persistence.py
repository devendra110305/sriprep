"""Offline unit tests for SriPrep courses catalog, SQLite persistence & session-backed certificates."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import certificate_service as cs
import courses_catalog as cc
import session_store as ss


class TestCoursesCatalog(unittest.TestCase):
    def test_catalog_has_seven_complete_seven_day_courses(self) -> None:
        courses = cc.list_courses()
        self.assertGreaterEqual(len(courses), 6)
        self.assertEqual(len(courses), 7)

        seen_ids = set()
        for course in courses:
            cid = course["course_id"]
            self.assertNotIn(cid, seen_ids)
            seen_ids.add(cid)
            self.assertEqual(len(course["days"]), 7)
            self.assertEqual(course["passing_daily_score"], 60)
            self.assertEqual(course["passing_capstone_score"], 70)

            day_nums = [d["day_number"] for d in course["days"]]
            self.assertEqual(day_nums, [1, 2, 3, 4, 5, 6, 7])
            for day in course["days"]:
                self.assertTrue(day["title"].strip())
                self.assertTrue(day["objective"].strip())
                self.assertTrue(len(day["micro_lesson"].split()) >= 70, f"Short lesson in {cid} D{day['day_number']}")
                self.assertTrue(4 <= len(day["key_terms"]) <= 6)
                self.assertTrue(day["sample_question"].strip())
                self.assertEqual(day["is_capstone"], day["day_number"] == 7)

    def test_catalog_helpers_and_filters(self) -> None:
        c = cc.get_course("sql-dbms")
        self.assertEqual(c["title"], "SQL & DBMS Interview Mastery")
        d7 = cc.get_day("sql-dbms", 7)
        self.assertTrue(d7["is_capstone"])
        md = cc.build_day_notes_markdown("sql-dbms", 1)
        self.assertIn("primary key", md)
        self.assertGreaterEqual(len(cc.list_courses(category="AI & ML")), 2)
        with self.assertRaises(KeyError):
            cc.get_course("does-not-exist")
        with self.assertRaises(ValueError):
            cc.get_day("sql-dbms", 8)


class TestSessionStoreAndCertificates(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test_progress.db"
        ss.init_db(self.db_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _complete_all_days(self, learner_id: str, course_id: str = "python-foundations", cap_score: float = 82.0) -> list[str]:
        sids: list[str] = []
        for day in range(1, 8):
            score = cap_score if day == 7 else 75.0 + day
            rec = ss.record_session(
                learner_id=learner_id,
                display_name="Alice <QA> & Dev",
                course_id=course_id,
                day_number=day,
                mode="course_viva_text",
                language_code="te-IN" if day % 2 == 0 else "en-IN",
                question_prompt=f"Q day {day}",
                learner_response=f"A day {day}",
                overall_score=score,
                factual_accuracy=score,
                readiness_score=score,
                feedback_summary="Good explanation.",
                provider_source="sarvam_prism",
                created_at=f"2026-12-{20 + day:02d}T10:00:00+00:00",
                db_path=self.db_path,
            )
            sids.append(rec["session_id"])
        return sids

    def test_persistence_roundtrip_and_dashboard_stats(self) -> None:
        ss.upsert_learner("u1", "Sri", "te-IN", db_path=self.db_path)
        ss.record_session(
            learner_id="u1",
            course_id="python-foundations",
            day_number=1,
            mode="course_viva_voice",
            language_code="te-IN",
            question_prompt="What is dynamic typing?",
            learner_response="Bound at runtime.",
            overall_score=78.0,
            factual_accuracy=80.0,
            readiness_score=76.0,
            feedback_summary="Solid.",
            created_at="2026-12-27T09:00:00+00:00",
            db_path=self.db_path,
        )
        ss.record_session(
            learner_id="u1",
            course_id=None,
            day_number=None,
            mode="custom_notes_viva",
            language_code="en-IN",
            question_prompt="Explain ACID",
            learner_response="Atomicity Consistency Isolation Durability",
            overall_score=88.0,
            factual_accuracy=90.0,
            readiness_score=86.0,
            feedback_summary="Clear.",
            created_at="2026-12-28T09:00:00+00:00",
            db_path=self.db_path,
        )

        # Re-init DB to simulate fresh connection/restart
        ss.init_db(self.db_path)
        all_rows = ss.get_sessions("u1", db_path=self.db_path)
        self.assertEqual(len(all_rows), 2)
        custom_only = ss.get_sessions("u1", course_id="__custom__", db_path=self.db_path)
        self.assertEqual(len(custom_only), 1)
        stats = ss.get_dashboard_stats("u1", db_path=self.db_path)
        self.assertEqual(stats["total_sessions"], 2)
        self.assertEqual(stats["active_streak"], 2)
        self.assertEqual(stats["total_completed_course_days"], 1)

    def test_ownership_isolation_and_delete_recalculates_progress(self) -> None:
        s1 = ss.record_session(
            learner_id="alice",
            course_id="sql-dbms",
            day_number=1,
            mode="course_viva_text",
            language_code="en-IN",
            question_prompt="Keys?",
            learner_response="Primary and foreign.",
            overall_score=74.0,
            factual_accuracy=75.0,
            readiness_score=73.0,
            feedback_summary="Passed.",
            db_path=self.db_path,
        )
        # Bob cannot read or delete Alice's session
        self.assertEqual(ss.get_sessions("bob", db_path=self.db_path), [])
        self.assertFalse(ss.delete_session("bob", s1["session_id"], db_path=self.db_path))

        # Alice adds a lower retry attempt, then deletes the passing one -> reverts to in_progress
        ss.record_session(
            learner_id="alice",
            course_id="sql-dbms",
            day_number=1,
            mode="course_viva_text",
            language_code="en-IN",
            question_prompt="Keys?",
            learner_response="Short.",
            overall_score=42.0,
            factual_accuracy=40.0,
            readiness_score=44.0,
            feedback_summary="Retry.",
            db_path=self.db_path,
        )
        p_before = ss.get_course_progress("alice", "sql-dbms", db_path=self.db_path)
        self.assertEqual(p_before["days"][0]["status"], "completed")
        self.assertEqual(p_before["days"][0]["attempts"], 2)

        self.assertTrue(ss.delete_session("alice", s1["session_id"], db_path=self.db_path))
        p_after = ss.get_course_progress("alice", "sql-dbms", db_path=self.db_path)
        self.assertEqual(p_after["days"][0]["status"], "in_progress")
        self.assertEqual(p_after["days"][0]["attempts"], 1)
        self.assertEqual(p_after["days"][0]["best_score"], 42.0)

    def test_certificate_gating_issuance_idempotency_and_tamper_detection(self) -> None:
        # Incomplete track blocked
        self._complete_all_days("alice", course_id="dsa-core", cap_score=65.0)
        elig_low = cs.evaluate_certificate_eligibility("alice", "dsa-core", db_path=self.db_path)
        self.assertFalse(elig_low["eligible"])
        self.assertIn(7, elig_low["missing_days"])
        with self.assertRaises(ValueError):
            cs.issue_certificate_from_sessions("alice", "Alice", "dsa-core", db_path=self.db_path)

        # Complete Day 7 with >= 70
        sids = self._complete_all_days("bob", course_id="python-foundations", cap_score=85.0)
        elig_ok = cs.evaluate_certificate_eligibility("bob", "python-foundations", db_path=self.db_path)
        self.assertTrue(elig_ok["eligible"])

        c1 = cs.issue_certificate_from_sessions("bob", "Bob <Dev> & Co", "python-foundations", db_path=self.db_path)
        c2 = cs.issue_certificate_from_sessions("bob", "Bob <Dev> & Co", "python-foundations", db_path=self.db_path)
        self.assertEqual(c1["cert_id"], c2["cert_id"])
        self.assertEqual(c1["sha256_digest"], c2["sha256_digest"])
        self.assertEqual(sorted(json.loads(c1["evidence_session_ids_json"])), sorted(sids))

        # Alice cannot verify Bob's cert as owned
        self.assertFalse(cs.verify_certificate_by_id("alice", c1["cert_id"], db_path=self.db_path)["found"])

        # Valid verification & tamper detection
        ver_dict = json.loads(cs.certificate_to_verification_json(c1))
        ok_res = cs.verify_certificate_payload(ver_dict, learner_id="bob", db_path=self.db_path)
        self.assertTrue(ok_res["valid_hash"])
        self.assertEqual(ok_res["matched_sessions"], 7)

        tampered_score = dict(ver_dict, avg_score=99.9)
        self.assertFalse(cs.verify_certificate_payload(tampered_score)["valid_hash"])

        tampered_name = dict(ver_dict, learner_name="Impostor")
        self.assertFalse(cs.verify_certificate_payload(tampered_name)["valid_hash"])

        # Valid XML-escaped SVG and HTML render
        svg = cs.render_certificate_svg(c1)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("Bob &lt;Dev&gt; &amp; Co", svg)
        self.assertNotIn("<foreignObject", svg)
        html_doc = cs.render_certificate_html(c1)
        self.assertIn("<!DOCTYPE html>", html_doc)

    def test_export_import_bundle_idempotent_and_validation(self) -> None:
        self._complete_all_days("alice", course_id="os-cs-fundamentals", cap_score=80.0)
        cs.issue_certificate_from_sessions("alice", "Alice", "os-cs-fundamentals", db_path=self.db_path)
        bundle = ss.export_learner_bundle("alice", db_path=self.db_path)

        # Fresh DB import
        db2 = Path(self._tmp.name) / "restored.db"
        res1 = ss.import_learner_bundle("alice_restored", bundle, db_path=db2)
        self.assertEqual(res1["imported_sessions"], 7)
        self.assertEqual(res1["skipped_sessions"], 0)
        self.assertEqual(res1["imported_certificates"], 1)

        # Re-import skips duplicates cleanly
        res2 = ss.import_learner_bundle("alice_restored", bundle, db_path=db2)
        self.assertEqual(res2["imported_sessions"], 0)
        self.assertEqual(res2["skipped_sessions"], 7)
        self.assertEqual(ss.get_course_progress("alice_restored", "os-cs-fundamentals", db_path=db2)["days_completed"], 7)

        # Invalid payloads rejected
        with self.assertRaises(ValueError):
            ss.import_learner_bundle("x", {"schema_version": "9.9"}, db_path=db2)
        with self.assertRaises(ValueError):
            ss.import_learner_bundle("x", "not-a-dict", db_path=db2)


if __name__ == "__main__":
    unittest.main()
