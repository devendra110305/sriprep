"""Offline unit/smoke tests for SriPrep (100% Sarvam-native, 14 languages, 0 API credits)."""

from __future__ import annotations

from pathlib import Path
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import sample_data
import sarvam_pipeline as sp

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestSarvamNativeOnly(unittest.TestCase):
    def test_zero_third_party_model_references(self) -> None:
        banned = re.compile(r"\b(deepseek|gemma|glm|kimi|qwen)\w*", flags=re.IGNORECASE)
        for filename in ("sarvam_pipeline.py", "app.py"):
            content = (PROJECT_ROOT / filename).read_text(encoding="utf-8")
            matches = banned.findall(content)
            self.assertEqual(matches, [], f"Found disallowed model references in {filename}: {matches}")

    def test_sarvam_flashcard_models_only(self) -> None:
        self.assertEqual(
            sp.SARVAM_FLASHCARD_MODEL_IDS,
            ("sarvam-105b", "sarvam-105b-conversations"),
        )
        self.assertEqual(
            [key for key, _ in sp.SARVAM_PRODUCTS],
            [
                "doc_ai",
                "sarvam_105b",
                "saaras",
                "dictate",
                "mayura",
                "prism",
                "bulbul",
                "voice_cloning",
                "voice_agent",
            ],
        )

    def test_voice_cloning_capability_matrix_and_clamp(self) -> None:
        supported = [
            name for name, meta in sp.LANGUAGES.items() if meta.get("supports_voice_cloning")
        ]
        unsupported = [
            meta["code"] for meta in sp.LANGUAGES.values() if not meta.get("supports_voice_cloning")
        ]
        self.assertEqual(len(supported), 12)
        self.assertIn("Assamese", supported)
        self.assertEqual(sorted(unsupported), ["sa-IN", "ur-IN"])

        long_text = "word " * 300
        self.assertGreater(len(long_text), 1000)
        clamped = sp.clamp_clone_text(long_text, max_chars=950)
        self.assertLessEqual(len(clamped), 950)
        self.assertGreater(len(clamped), 900)

    def test_voice_agent_prompt_pack(self) -> None:
        pack = sp.build_voice_agent_prompt_pack(
            notes_markdown="# ACID\nAtomicity, Consistency, Isolation, Durability.",
            source_name="dbms_and_sql_internals.pdf",
            target_language="Telugu",
        )
        self.assertIn("dbms_and_sql_internals.pdf", pack)
        self.assertIn("Telugu", pack)
        self.assertIn("Knowledge Base", pack)
        self.assertIn("Atomicity", pack)

    def test_build_voice_agent_embed_html_and_markdown_rejection(self) -> None:
        # Reject plain Markdown prompts even if accidentally placed in EMBED_HTML
        self.assertIsNone(
            sp.build_voice_agent_embed_html(
                config={"embed_html": "# SriPrep — Sarvam Voice Agent Knowledge Base"}
            )
        )
        # Auto-build valid <sarvam-widget> HTML from the 4 structured keys (fake test values only)
        built = sp.build_voice_agent_embed_html(
            config={
                "embed_html": "# accidental markdown",
                "api_key": "fake_test_key",
                "app_id": "test-app-123",
                "org_id": "test-org-456",
                "workspace_id": "test-ws-789",
            },
            user_id='learner"1',
        )
        self.assertIsNotNone(built)
        self.assertIn("<script", built or "")
        self.assertIn("<sarvam-widget", built or "")
        self.assertIn('button-text="Start Viva Call"', built or "")
        self.assertIn("test-app-123", built or "")
        self.assertIn("learner&quot;1", built or "")


class TestFourteenLanguageRegistry(unittest.TestCase):
    REQUIRED_FIELDS = {
        "code",
        "native_name",
        "tier",
        "supports_tts",
        "supports_mayura",
        "supports_transliterate",
        "dictate_code",
    }

    def test_exactly_fourteen_languages_with_required_fields(self) -> None:
        self.assertEqual(len(sp.LANGUAGES), 14)
        for name, meta in sp.LANGUAGES.items():
            missing = self.REQUIRED_FIELDS - set(meta.keys())
            self.assertFalse(missing, f"Language '{name}' missing fields: {missing}")
            self.assertIn(meta["tier"], (1, 2))
            self.assertTrue(meta["code"].endswith("-IN"))

    def test_odia_uses_od_in_for_rest_and_or_in_for_dictate(self) -> None:
        odia = sp.get_language_meta("Odia")
        self.assertEqual(odia["code"], "od-IN")
        self.assertEqual(odia["dictate_code"], "or-IN")
        self.assertEqual(sp.get_dictate_language_code("od-IN"), "or-IN")
        self.assertTrue(odia["supports_tts"])
        self.assertTrue(odia["supports_mayura"])

    def test_tier2_languages_auto_route_to_sarvam_translate_and_disable_tts(self) -> None:
        for code in ("as-IN", "ur-IN", "sa-IN"):
            meta = sp.get_language_meta(code)
            self.assertEqual(meta["tier"], 2)
            self.assertFalse(meta["supports_tts"])
            self.assertFalse(meta["supports_mayura"])
            self.assertFalse(meta["supports_transliterate"])
            self.assertEqual(
                sp.resolve_translation_model(code, requested_model="mayura:v1"),
                "sarvam-translate:v1",
            )
            self.assertEqual(sp.transliterate_to_roman("Sample", code), "Sample")

    def test_tier1_keeps_mayura_when_requested(self) -> None:
        self.assertEqual(
            sp.resolve_translation_model("te-IN", requested_model="mayura:v1"),
            "mayura:v1",
        )


class TestSmartChunking(unittest.TestCase):
    def test_chunk_study_notes_splits_70k_document_with_overlap(self) -> None:
        sections = [
            f"## Section {i}: Topic {i}\n" + (f"Detailed concept explanation for module {i}. " * 35)
            for i in range(1, 55)
        ]
        big_doc = "\n\n".join(sections)
        self.assertGreater(len(big_doc), 70000)

        chunks = sp.chunk_study_notes(big_doc, chunk_size=1100, overlap=150)
        self.assertGreater(len(chunks), 60)
        self.assertTrue(all(len(c) <= 1200 for c in chunks))
        self.assertTrue(any("Section 54" in c for c in chunks))

        ctx, label = sp.retrieve_relevant_context_with_meta(big_doc, "Section 54", top_k=6)
        self.assertEqual(label, sp.SMART_CHUNKING_LABEL)
        self.assertIn("Section 54", ctx)

    def test_short_doc_uses_full_context(self) -> None:
        short_doc = "# Short Notes\nRAG grounds LLM responses with retrieved documents."
        ctx, label = sp.retrieve_relevant_context_with_meta(short_doc, "RAG")
        self.assertEqual(label, sp.FULL_CONTEXT_LABEL)
        self.assertEqual(ctx, short_doc)

    def test_tfidf_chunk_scoring_matches_keywords(self) -> None:
        chunks = [f"## Section {i}\nKeyword_{i} explained clearly." for i in range(12)]
        ctx = sp._fallback_retrieve_chunks(chunks, "Keyword_10", top_k=3)
        self.assertIn("Keyword_10", ctx)


class TestDocumentPhotosAndBundledPDFs(unittest.TestCase):
    def test_detect_document_mime(self) -> None:
        self.assertEqual(sp.detect_document_mime("notes.pdf"), "application/pdf")
        self.assertEqual(sp.detect_document_mime("whiteboard.PNG"), "image/png")
        self.assertEqual(sp.detect_document_mime("handwritten.jpg"), "image/jpeg")
        self.assertEqual(sp.detect_document_mime("page2.jpeg"), "image/jpeg")
        with self.assertRaises(ValueError):
            sp.detect_document_mime("notes.docx")

    def test_bundled_pdfs_discovered(self) -> None:
        pdfs = sample_data.discover_bundled_pdfs()
        self.assertGreaterEqual(len(pdfs), 2)
        names = [p.name for p in pdfs]
        self.assertIn("rag_and_vector_search.pdf", names)
        self.assertIn("dbms_and_sql_internals.pdf", names)
        for p in pdfs:
            self.assertTrue(p.read_bytes().startswith(b"%PDF-1.4"))
            self.assertIsNotNone(sample_data.get_fallback_markdown_for_pdf(p.name))


class TestCertificateAndLauncher(unittest.TestCase):
    def test_certificate_svg_and_html_valid_and_escaped(self) -> None:
        svg = sp.generate_certificate_svg(
            learner_name="Sri <Test>",
            study_document="rag_and_vector_search.pdf",
            language_name="Telugu (తెలుగు)",
            avg_readiness=88,
            avg_accuracy=91,
            mastery_tier=sp.compute_mastery_tier(88),
            date_str="December 26, 2026",
        )
        self.assertIn("<svg", svg)
        self.assertIn("</svg>", svg)
        self.assertNotIn("<foreignObject", svg)
        self.assertIn('font-family="Arial, Helvetica, sans-serif"', svg)
        self.assertIn("Sri &lt;Test&gt;", svg)
        self.assertIn("88%", svg)
        self.assertIn("91%", svg)
        self.assertIn("December 26, 2026", svg)
        self.assertIn("Interview Distinction", svg)

        html_doc = sp.generate_certificate_html(
            learner_name="Sri",
            study_document="notes.pdf",
            language_name="Tamil",
            avg_readiness=78,
            avg_accuracy=80,
            mastery_tier=sp.compute_mastery_tier(78),
        )
        self.assertIn("<!DOCTYPE html>", html_doc)
        self.assertIn("window.print()", html_doc)

    def test_launcher_bat_generator(self) -> None:
        bat = sp.generate_launcher_bat("https://sriprep.streamlit.app")
        self.assertIn("@echo off", bat)
        self.assertIn("--app=", bat)
        self.assertIn("https://sriprep.streamlit.app", bat)
        fallback = sp.generate_launcher_bat("javascript:alert(1)")
        self.assertIn("https://sriprep.streamlit.app/", fallback)

    def test_pwa_manifest_icons_and_ios_install_hint(self) -> None:
        from pathlib import Path
        import json

        pwa_dir = Path(__file__).resolve().parent.parent / "pwa"
        manifest = json.loads((pwa_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("short_name"), "SriPrep")
        declared = {item["src"]: item.get("sizes") for item in manifest.get("icons", [])}
        self.assertIn("icon.svg", declared)
        self.assertEqual(declared.get("icon-192.png"), "192x192")
        self.assertEqual(declared.get("icon-512.png"), "512x512")
        for src in declared:
            self.assertTrue((pwa_dir / src).is_file(), f"Missing PWA icon: {src}")
        app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
        self.assertIn("iPhone / iPad (Safari)", app_src)
        self.assertIn("Add to Home Screen", app_src)


class TestLoginGateAndSafeAnalytics(unittest.TestCase):
    def test_evaluate_login_state_all_branches(self) -> None:
        logged_in_user = SimpleNamespace(is_logged_in=True, name="Sri", email="sri@example.com")
        logged_out_user = SimpleNamespace(is_logged_in=False)

        self.assertEqual(
            sp.evaluate_login_state(logged_in_user, has_auth_config=True, dev_bypass_env="0"),
            "logged_in",
        )
        self.assertEqual(
            sp.evaluate_login_state(logged_out_user, has_auth_config=True, dev_bypass_env="1"),
            "login_required",
        )
        self.assertEqual(
            sp.evaluate_login_state(logged_out_user, has_auth_config=False, dev_bypass_env="1"),
            "dev_bypass",
        )
        self.assertEqual(
            sp.evaluate_login_state(logged_out_user, has_auth_config=False, dev_bypass_env="0"),
            "login_required",
        )

    def test_auth_config_placeholder_and_real_detection(self) -> None:
        self.assertFalse(sp.is_valid_auth_config(None))
        self.assertFalse(sp.is_valid_auth_config({}))
        self.assertFalse(
            sp.is_valid_auth_config(
                {
                    "client_id": "<paste-google-client-id>",
                    "client_secret": "<paste-google-client-secret>",
                }
            )
        )
        self.assertFalse(
            sp.is_valid_auth_config(
                {
                    "client_id": "your_client_id",
                    "client_secret": "real-secret-value",
                }
            )
        )
        self.assertTrue(
            sp.is_valid_auth_config(
                {
                    "client_id": "123456789.apps.googleusercontent.com",
                    "client_secret": "fake-google-secret-for-unit-test",
                }
            )
        )

    def test_safe_secret_and_missing_auth_guest_safety(self) -> None:
        class MissingSecrets:
            def get(self, key: str, default=None):
                raise RuntimeError("No secrets.toml found")

        with patch("streamlit.secrets", MissingSecrets()), patch.dict(
            "os.environ", {}, clear=True
        ):
            self.assertEqual(sp._safe_secret("OPTIONAL_KEY", "fallback"), "fallback")
            self.assertFalse(sp.has_auth_secrets())
            self.assertEqual(sp.get_admin_emails(), set())
            self.assertEqual(sp._read_config_value("SARVAM_VOICE_AGENT_APP_ID"), "")

        with patch("streamlit.secrets", {"OPTIONAL_KEY": "ok_value"}):
            self.assertEqual(sp._safe_secret("OPTIONAL_KEY", "fallback"), "ok_value")
            self.assertEqual(sp._safe_secret("ABSENT_KEY", "fallback"), "fallback")
            self.assertFalse(sp.has_auth_secrets())

    def test_linux_safe_absolute_paths(self) -> None:
        self.assertTrue(sp.PROJECT_ROOT.is_absolute())
        self.assertTrue(sp.DEFAULT_TELEMETRY_DB.is_absolute())
        self.assertEqual(sp.DEFAULT_TELEMETRY_DB.parent, sp.PROJECT_ROOT)
        self.assertTrue(sample_data.PDFS_DIR.is_absolute())
        for pdf_path in sample_data.discover_bundled_pdfs():
            self.assertTrue(pdf_path.is_absolute())
            self.assertTrue(pdf_path.exists())

    def test_admin_emails_case_insensitive_and_trimmed(self) -> None:
        raw = "  Admin@Example.com , second@TEAM.org  "
        self.assertTrue(sp.is_admin_email("admin@example.com", raw_admins=raw))
        self.assertTrue(sp.is_admin_email("  SECOND@team.org ", raw_admins=raw))
        self.assertFalse(sp.is_admin_email("guest@demo.local", raw_admins=raw))
        self.assertFalse(sp.is_admin_email("", raw_admins=raw))

    def test_safe_analytics_swallows_all_exceptions(self) -> None:
        class BrokenTracker:
            def init(self) -> None:
                raise RuntimeError("init boom")

            def identify(self, uid: str) -> None:
                raise RuntimeError(f"identify boom {uid}")

            def page(self, p: str) -> None:
                raise RuntimeError(f"page boom {p}")

            def event(self, name: str, props: dict) -> None:
                raise RuntimeError(f"event boom {name}")

        safe = sp.SafeAnalytics(tracker=BrokenTracker())
        safe.init()
        safe.identify("user@example.com")
        safe.page("viva")
        safe.event("sprint_started", {"language": "te-IN"})


class TestJsonAndNormalization(unittest.TestCase):
    def test_extract_json_variants(self) -> None:
        self.assertEqual(sp._extract_json('{"topic": "RAG"}'), {"topic": "RAG"})
        self.assertEqual(
            sp._extract_json('```json\n{"topic": "Odia"}\n```'),
            {"topic": "Odia"},
        )
        self.assertEqual(
            sp._extract_json('Text [{"front": "Q", "back": "A"}] End'),
            [{"front": "Q", "back": "A"}],
        )
        with self.assertRaises(ValueError):
            sp._extract_json("")

    def test_normalize_drill_and_flashcards(self) -> None:
        drill = sp._normalize_drill_payload(
            {
                "topic": "B+ Tree",
                "question": "Explain range scans",
                "reference_points": ["P1", "P2", "P3", "P4"],
                "keyterms": [f"K{i}" for i in range(25)] + ["k0"],
            }
        )
        self.assertEqual(len(drill["reference_points"]), 3)
        self.assertEqual(len(drill["keyterms"]), 20)
        self.assertTrue(bool(drill["hint"]))

        cards = sp._normalize_flashcards(
            {"flashcards": [{"front": f"Q{i}", "back": f"A{i}", "tag": "T"} for i in range(7)]}
        )
        self.assertEqual(len(cards), 5)

    def test_input_guards(self) -> None:
        with self.assertRaises(ValueError):
            sp.parse_study_pdf(b"")
        with self.assertRaises(ValueError):
            sp.generate_drill("", target_language="Kannada")
        with self.assertRaises(ValueError):
            sp.generate_flashcards("notes", model_id="sarvam-m")
        with self.assertRaises(ValueError):
            sp.generate_flashcards("notes", model_id="invalid-model")
        with self.assertRaises(ValueError):
            sp.transcribe_explanation(b"")
        with self.assertRaises(ValueError):
            sp.dictate_study_notes(b"")
        with self.assertRaises(ValueError):
            sp.evaluate_readiness("Q", ["A"], "   ")
        with self.assertRaises(ValueError):
            sp.synthesize_speech("   ")


if __name__ == "__main__":
    unittest.main()
