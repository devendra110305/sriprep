"""Pure offline unit tests for SriPrep's CSS 3D design system & learning components."""

from __future__ import annotations

import unittest

import ui_3d


class TestUi3D(unittest.TestCase):
    def test_theme_css_tokens_and_reduced_motion(self) -> None:
        css = ui_3d.inject_3d_theme_css()
        self.assertIn("#090D16", css)
        self.assertIn("#0D1321", css)
        self.assertIn("#EA580C", css)
        self.assertIn("prefers-reduced-motion: reduce", css)
        self.assertIn("max-width: 1480px", css)
        self.assertIn("focus-visible", css)

    def test_engines_badge_counts_honest_never_hardcoded(self) -> None:
        keys = [f"p{i}" for i in range(9)]
        zero = ui_3d.compute_engines_badge_counts({}, configured_count=0, product_keys=keys)
        self.assertEqual(zero, {"used": 0, "configured": 0, "total": 9})

        partial = ui_3d.compute_engines_badge_counts(
            {"p0": 2, "p3": 1, "p8": 0}, configured_count=7, product_keys=keys
        )
        self.assertEqual(partial, {"used": 2, "configured": 7, "total": 9})

        clamped = ui_3d.compute_engines_badge_counts(
            {k: 1 for k in keys}, configured_count=99, product_keys=keys
        )
        self.assertEqual(clamped, {"used": 9, "configured": 9, "total": 9})

    def test_3d_orb_and_stepper_accessible_and_reduced_motion(self) -> None:
        orb = ui_3d.build_skill_constellation_orb_html()
        self.assertIn("తెలుగు", orb)
        self.assertIn("ଓଡ଼ିଆ", orb)
        self.assertIn("prefers-reduced-motion: reduce", orb)
        self.assertIn('role="img"', orb)

        step = ui_3d.build_3d_stepper_html(3)
        self.assertEqual(step.count("sri3d-node-done"), 2)
        self.assertEqual(step.count("sri3d-node-active"), 1)
        self.assertIn("Prism Scored", step)

    def test_3d_flip_flashcard_escapes_xss_and_quotes(self) -> None:
        card_html = ui_3d.build_3d_flip_flashcard_html(
            front='<script>alert("x")</script> What is JOIN?',
            back="<b>Combines</b> rows with 'keys'",
            tag='SQL <"core">',
            index=1,
            total=5,
            mastered=True,
        )
        self.assertNotIn("<script>alert", card_html)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", card_html)
        self.assertIn("&lt;b&gt;Combines&lt;/b&gt;", card_html)
        self.assertIn("&#x27;keys&#x27;", card_html)
        self.assertIn("Mastered", card_html)
        self.assertIn("prefers-reduced-motion: reduce", card_html)
        self.assertIn('tabindex="0"', card_html)

    def test_3d_skill_path_0_partial_and_7_of_7_and_xss_escape(self) -> None:
        def make_days(done_count: int, in_prog_day: int | None = None) -> list[dict]:
            out = []
            for d in range(1, 8):
                status = "completed" if d <= done_count else ("in_progress" if d == in_prog_day else "not_started")
                out.append({
                    "day_number": d,
                    "title": f'Topic <img src=x onerror=alert({d})>',
                    "objective": f"Obj {d}",
                    "status": status,
                    "is_capstone": (d == 7),
                    "best_score": 80.0 if status == "completed" else 0.0,
                    "threshold": 70 if d == 7 else 60,
                    "attempts": 1 if status != "not_started" else 0,
                })
            return out

        h0 = ui_3d.build_3d_skill_path_html(make_days(0))
        self.assertEqual(h0.count("sri3d-step-done"), 0)
        self.assertEqual(h0.count("sri3d-step-next"), 1)
        self.assertIn("Next Step", h0)
        self.assertNotIn("<img src=x", h0)

        h3 = ui_3d.build_3d_skill_path_html(make_days(3, in_prog_day=4))
        self.assertEqual(h3.count("sri3d-step-done"), 3)
        self.assertEqual(h3.count("sri3d-step-next"), 1)
        self.assertIn("Continue", h3)

        h7 = ui_3d.build_3d_skill_path_html(make_days(7))
        self.assertEqual(h7.count("sri3d-step-done"), 7)
        self.assertEqual(h7.count("sri3d-step-next"), 0)
        self.assertIn("CAPSTONE", h7)

    def test_voice_agent_studio_frame_fallback_and_passthrough(self) -> None:
        framed = ui_3d.build_voice_agent_studio_frame_html('<sarvam-widget app-id="demo"></sarvam-widget>')
        self.assertIn("3D Call Studio", framed)
        self.assertIn("fallback-note", framed)
        self.assertIn("<sarvam-widget", framed)

        full_doc = "<!DOCTYPE html><html><body>ok</body></html>"
        self.assertEqual(ui_3d.build_voice_agent_studio_frame_html(full_doc), full_doc)


if __name__ == "__main__":
    unittest.main()
