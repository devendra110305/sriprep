"""Offline unit tests for SriPrep Auth Service & Multilingual AI Voice Assistant."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import auth_service as auth
import voice_assistant as va


class TestAuthService(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "auth_test.db"
        auth.init_auth_db(self.db_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_password_hashing_unique_salts_and_verify(self) -> None:
        h1 = auth.hash_password("StudyPass123")
        h2 = auth.hash_password("StudyPass123")
        self.assertNotEqual(h1, h2)
        self.assertTrue(h1.startswith("pbkdf2_sha256$"))
        self.assertTrue(auth.verify_password("StudyPass123", h1))
        self.assertFalse(auth.verify_password("WrongPass123", h1))
        self.assertFalse(auth.verify_password("StudyPass123", "malformed"))

    def test_validate_signup_inputs(self) -> None:
        self.assertTrue(auth.validate_signup_inputs("Sri Dev", "sri@example.com", "Pass1234", "Pass1234")[0])
        self.assertFalse(auth.validate_signup_inputs("A", "sri@example.com", "Pass1234", "Pass1234")[0])
        self.assertFalse(auth.validate_signup_inputs("Sri Dev", "bad-email", "Pass1234", "Pass1234")[0])
        self.assertFalse(auth.validate_signup_inputs("Sri Dev", "sri@example.com", "short1", "short1")[0])
        self.assertFalse(auth.validate_signup_inputs("Sri Dev", "sri@example.com", "onlyletters", "onlyletters")[0])
        self.assertFalse(auth.validate_signup_inputs("Sri Dev", "sri@example.com", "Pass1234", "Mismatch1")[0])

    def test_register_and_authenticate_roundtrip(self) -> None:
        u = auth.register_local_user(
            "Sri Learner", "  Sri@Example.COM ", "Learn2026", preferred_language="te-IN", db_path=self.db_path
        )
        self.assertNotIn("password_hash", u)
        self.assertEqual(u["email"], "sri@example.com")
        self.assertFalse(u["email_verified"])
        self.assertEqual(u["auth_provider"], "local")

        # Duplicate email rejected
        with self.assertRaises(ValueError):
            auth.register_local_user("Dup", "SRI@example.com", "Learn2026", db_path=self.db_path)

        # Case-insensitive login succeeds without exposing hash
        logged = auth.authenticate_local_user("SRI@example.com", "Learn2026", db_path=self.db_path)
        self.assertEqual(logged["user_id"], u["user_id"])
        self.assertNotIn("password_hash", logged)

    def test_login_throttling_and_reset(self) -> None:
        auth.register_local_user("Lock Test", "lock@example.com", "Secure123", db_path=self.db_path)
        t0 = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
        for i in range(5):
            with self.assertRaises(ValueError):
                auth.authenticate_local_user("lock@example.com", "Wrong999", db_path=self.db_path, now_override=t0 + timedelta(seconds=i))

        # 6th attempt within lockout window is throttled
        with self.assertRaises(PermissionError):
            auth.authenticate_local_user("lock@example.com", "Secure123", db_path=self.db_path, now_override=t0 + timedelta(minutes=2))

        # After 5+ minutes lockout expires and valid login resets counter
        ok_user = auth.authenticate_local_user("lock@example.com", "Secure123", db_path=self.db_path, now_override=t0 + timedelta(minutes=6))
        self.assertEqual(ok_user["email"], "lock@example.com")

    def test_change_local_password(self) -> None:
        u = auth.register_local_user("PW User", "pw@example.com", "OldPass123", db_path=self.db_path)
        with self.assertRaises(ValueError):
            auth.change_local_password(u["user_id"], "WrongOld1", "NewPass456", "NewPass456", db_path=self.db_path)
        self.assertTrue(auth.change_local_password(u["user_id"], "OldPass123", "NewPass456", "NewPass456", db_path=self.db_path))
        with self.assertRaises(ValueError):
            auth.authenticate_local_user("pw@example.com", "OldPass123", db_path=self.db_path)
        self.assertEqual(auth.authenticate_local_user("pw@example.com", "NewPass456", db_path=self.db_path)["user_id"], u["user_id"])

    def test_is_admin_user_strict_rules(self) -> None:
        admins = "admin@sriprep.dev, Lead@Team.org"
        guest = auth.create_guest_session()
        local_unverified = {"email": "admin@sriprep.dev", "auth_provider": "local", "email_verified": False}
        oidc_verified = {"email": "ADMIN@sriprep.dev", "auth_provider": "google_oidc", "email_verified": True}
        oidc_nonadmin = {"email": "student@example.com", "auth_provider": "google_oidc", "email_verified": True}

        self.assertFalse(auth.is_admin_user(guest, raw_admin_emails=admins, dev_bypass_env="1"))
        self.assertFalse(auth.is_admin_user(local_unverified, raw_admin_emails=admins, dev_bypass_env="0"))
        self.assertTrue(auth.is_admin_user(local_unverified, raw_admin_emails=admins, dev_bypass_env="1"))
        self.assertTrue(auth.is_admin_user(oidc_verified, raw_admin_emails=admins, dev_bypass_env="0"))
        self.assertFalse(auth.is_admin_user(oidc_nonadmin, raw_admin_emails=admins, dev_bypass_env="1"))

    def test_is_google_oauth_configured_missing_secrets_safe(self) -> None:
        class BrokenSecrets:
            def get(self, key: str, default=None):
                raise RuntimeError("No secrets file")

        with patch("streamlit.secrets", BrokenSecrets()):
            self.assertFalse(auth.is_google_oauth_configured())

        with patch("streamlit.secrets", {"auth": {"client_id": "<paste>", "client_secret": "abc", "redirect_uri": "https://x"}}):
            self.assertFalse(auth.is_google_oauth_configured())

        with patch("streamlit.secrets", {"auth": {"client_id": "123.apps.googleusercontent.com", "client_secret": "fake-secret-for-test", "redirect_uri": "https://sriprep.streamlit.app/oauth2callback"}}):
            self.assertTrue(auth.is_google_oauth_configured())


class TestVoiceAssistant(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "va_test.db"
        va.init_assistant_db(self.db_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_intent_classifier(self) -> None:
        self.assertEqual(va.classify_intent("Explain normalization simply"), "explain")
        self.assertEqual(va.classify_intent("Quiz me on B+ trees"), "quiz")
        self.assertEqual(va.classify_intent("Give me a real-world example of caching"), "example")
        self.assertEqual(va.classify_intent("Summarize my notes"), "summarize")
        self.assertEqual(va.classify_intent("What should I study next?"), "study_coach")
        self.assertEqual(va.classify_intent("Explain in Telugu keeping English terms"), "translate_terms")
        self.assertEqual(va.classify_intent("Hello there"), "general_qa")

    def test_strip_markdown_for_tts(self) -> None:
        raw = "## ACID\n- **Atomicity** keeps `all-or-nothing` via [WAL](https://x.test)."
        plain = va.strip_markdown_for_tts(raw)
        self.assertNotIn("##", plain)
        self.assertNotIn("**", plain)
        self.assertNotIn("`", plain)
        self.assertIn("Atomicity", plain)
        self.assertIn("WAL", plain)

    def test_generate_reply_mocked_and_fallback_and_tier2(self) -> None:
        fake_resp = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content='{"spoken_reply":"**ACID** protects transactions safely.","detailed_notes":"- Atomicity\\n- Durability","suggested_followups":["Quiz me","Give example"]}'
                    )
                )
            ]
        )
        fake_client = SimpleNamespace(chat=SimpleNamespace(completions=lambda **kw: fake_resp))
        res = va.generate_assistant_reply(
            user_query="Explain ACID simply",
            target_language="Odia",
            notes_markdown="# DBMS\nACID guarantees safe transactions.",
            client_override=fake_client,
        )
        self.assertEqual(res["provider_source"], "sarvam_105b")
        self.assertEqual(res["language_code"], "od-IN")
        self.assertNotIn("**", res["spoken_reply"])
        self.assertEqual(len(res["suggested_followups"]), 2)

        # Tier-2 skips TTS cleanly without raising
        wav, eng = va.synthesize_assistant_speech("Test", language_code="sa-IN")
        self.assertIsNone(wav)
        self.assertEqual(eng, "tier2_no_tts")

        # API error degrades cleanly to local fallback
        broken_client = SimpleNamespace(chat=SimpleNamespace(completions=lambda **kw: (_ for _ in ()).throw(TimeoutError("timeout"))))
        fb = va.generate_assistant_reply(
            user_query="Summarize my notes",
            target_language="Assamese",
            notes_markdown="Normalization removes anomalies.",
            client_override=broken_client,
        )
        self.assertEqual(fb["provider_source"], "fallback_local")
        self.assertEqual(fb["language_code"], "as-IN")
        self.assertIn("Normalization", fb["spoken_reply"])

    def test_chat_persistence_isolation_and_transcript_export(self) -> None:
        va.save_message("user_a", "user", "What is a B+ Tree?", "en-IN", db_path=self.db_path)
        va.save_message("user_a", "assistant", "It keeps sorted leaf nodes.", "en-IN", db_path=self.db_path)
        va.save_message("user_b", "user", "Explain TCP.", "te-IN", db_path=self.db_path)

        a_msgs = va.get_messages("user_a", db_path=self.db_path)
        b_msgs = va.get_messages("user_b", db_path=self.db_path)
        self.assertEqual(len(a_msgs), 2)
        self.assertEqual(len(b_msgs), 1)

        md = va.export_transcript_markdown(a_msgs, user_name="Alice")
        self.assertIn("Alice", md)
        self.assertIn("B+ Tree", md)
        self.assertNotIn("SARVAM_API_KEY", md)

        va.clear_messages("user_a", db_path=self.db_path)
        self.assertEqual(len(va.get_messages("user_a", db_path=self.db_path)), 0)
        self.assertEqual(len(va.get_messages("user_b", db_path=self.db_path)), 1)


if __name__ == "__main__":
    unittest.main()
