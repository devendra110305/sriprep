"""Offline unit tests for SriPrep's 14-language instant UI localization registry."""

from __future__ import annotations

import unittest

from sarvam_pipeline import LANGUAGES
import ui_i18n


class TestUiI18n(unittest.TestCase):
    def test_all_fourteen_languages_present_with_core_keys(self) -> None:
        required_keys = ("hero_tagline", "start_viva", "nav_dashboard", "nav_viva", "nav_courses", "dash_title")
        self.assertEqual(set(ui_i18n.supported_ui_languages()), set(LANGUAGES.keys()))
        self.assertEqual(len(ui_i18n.supported_ui_languages()), 14)
        for lang in LANGUAGES:
            for key in required_keys:
                val = ui_i18n.t(key, lang)
                self.assertTrue(isinstance(val, str) and val.strip(), f"Missing {lang}.{key}")

    def test_fallback_and_nav_translation_and_rtl(self) -> None:
        self.assertEqual(ui_i18n.t("dash_title", "UnknownLang"), "Learning & Readiness Dashboard")
        self.assertEqual(ui_i18n.t("nonexistent_key", "Telugu"), "nonexistent_key")
        self.assertIn("డాష్‌బోర్డ్", ui_i18n.translate_nav_label("📈 Dashboard", "Telugu"))
        self.assertIn("डैशबोर्ड", ui_i18n.translate_nav_label("📈 Dashboard", "Hindi"))
        self.assertIn("டாஷ்போர்டு", ui_i18n.translate_nav_label("📈 Dashboard", "Tamil"))
        self.assertIn("ଡ୍ୟାଶବୋର୍ଡ", ui_i18n.translate_nav_label("📈 Dashboard", "Odia"))
        self.assertTrue(ui_i18n.is_rtl_language("Urdu"))
        self.assertFalse(ui_i18n.is_rtl_language("Telugu"))


if __name__ == "__main__":
    unittest.main()
