"""Pure mocked offline unit tests for Sarvam Managed Agents (Cowork) client wrapper."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

import managed_agent_client as mac


class _FakeStreamCM:
    def __init__(self, events: list[object]) -> None:
        self._events = events

    def __enter__(self) -> list[object]:
        return self._events

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class TestManagedAgentClient(unittest.TestCase):
    def test_missing_api_key_or_agent_id_reports_unconfigured(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            cfg_empty = mac.get_managed_agent_config(secrets={})
            self.assertFalse(cfg_empty["configured"])
            self.assertFalse(cfg_empty["has_api_key"])
            self.assertFalse(cfg_empty["has_agent_id"])

            cfg_key_only = mac.get_managed_agent_config(secrets={"SARVAM_API_KEY": "fake_key_123"})
            self.assertFalse(cfg_key_only["configured"])
            self.assertTrue(cfg_key_only["has_api_key"])
            self.assertFalse(cfg_key_only["has_agent_id"])
            self.assertNotIn("fake_key_123", repr(cfg_key_only))

            cfg_id_only = mac.get_managed_agent_config(secrets={"SARVAM_MANAGED_AGENT_ID": "agt_abc"})
            self.assertFalse(cfg_id_only["configured"])
            self.assertFalse(cfg_id_only["has_api_key"])
            self.assertTrue(cfg_id_only["has_agent_id"])

            cfg_both = mac.get_managed_agent_config(
                secrets={"SARVAM_API_KEY": "fake_key_123", "SARVAM_MANAGED_AGENT_ID": "agt_abc"}
            )
            self.assertTrue(cfg_both["configured"])
            self.assertEqual(cfg_both["agent_id"], "agt_abc")

    def test_stream_turn_deltas_yields_only_text_delta(self) -> None:
        events = [
            {"type": "status", "state": "running"},
            {"type": "metadata", "turn_id": "t1"},
            {"type": "text-delta", "delta": "Day 1: "},
            {"type": "reasoning-delta", "delta": "thinking..."},
            {"type": "text-delta", "delta": "Master ACID properties."},
            {"type": "done"},
        ]
        session = MagicMock()
        session.turns.stream.return_value = _FakeStreamCM(events)

        chunks = list(mac.stream_turn_deltas(session, "Make a plan"))
        self.assertEqual(chunks, ["Day 1: ", "Master ACID properties."])
        session.turns.stream.assert_called_once()

    def test_oversized_study_context_truncated_and_framed(self) -> None:
        big_notes = "X" * 10000
        prompt = mac.format_study_prompt("Build plan", study_context=big_notes)
        self.assertIn("<study_notes>", prompt)
        self.assertIn("</study_notes>", prompt)
        self.assertIn("untrusted reference data", prompt)
        self.assertIn("X" * 3000, prompt)
        self.assertNotIn("X" * 3001, prompt)
        self.assertIn("Learner request: Build plan", prompt)

    def test_format_managed_agent_error_maps_401_409_and_scrubs_secrets(self) -> None:
        with patch.dict("os.environ", {"SARVAM_API_KEY": "sk_test_supersecretvalue"}, clear=False):
            err_401 = RuntimeError("HTTP 401 CHAT_UNAUTHORIZED key=sk_test_supersecretvalue")
            msg_401 = mac.format_managed_agent_error(err_401)
            self.assertIn("Unauthorized (401)", msg_401)
            self.assertNotIn("sk_test_supersecretvalue", msg_401)

            err_409 = RuntimeError("409 CHAT_CONFLICT reason=AGENT_NOT_DEPLOYED")
            msg_409 = mac.format_managed_agent_error(err_409)
            self.assertIn("Agent is not deployed (409)", msg_409)

            err_other = RuntimeError("Bearer sk_live_anothersecret123 failed badly")
            msg_other = mac.format_managed_agent_error(err_other)
            self.assertNotIn("sk_live_anothersecret123", msg_other)
            self.assertIn("[REDACTED", msg_other)

    def test_load_agent_calls_get_and_never_create(self) -> None:
        fake_client = MagicMock()
        sentinel_agent = object()
        fake_client.agents.get.return_value = sentinel_agent

        result = mac.load_agent(fake_client, "  agt_deployed_123  ")
        self.assertIs(result, sentinel_agent)
        fake_client.agents.get.assert_called_once_with("agt_deployed_123")
        fake_client.agents.create.assert_not_called()

    def test_format_study_prompt_includes_direct_reply_guideline(self) -> None:
        prompt = mac.format_study_prompt("build a 7 day plan to python")
        self.assertIn("Response guideline:", prompt)
        self.assertIn("instead of calling the clarify tool", prompt)
        self.assertIn("Learner request: build a 7 day plan to python", prompt)

    def test_stream_turn_deltas_captures_clarify_request(self) -> None:
        clarify_payload = {
            "requestId": "req_clarify_1",
            "questions": [
                {
                    "id": "level",
                    "prompt": "What is your current Python level?",
                    "inputType": "single_select",
                    "choices": ["Beginner", "Intermediate"],
                }
            ],
        }
        events = [
            {"type": "tool-input-start", "toolName": "clarify"},
            {"type": "data-clarify-request", "data": clarify_payload},
            {"type": "reasoning-delta", "delta": "waiting for user"},
            {"type": "finish"},
        ]
        session = MagicMock()
        session.turns.stream.return_value = _FakeStreamCM(events)

        captured: list[dict[str, object]] = []
        chunks = list(mac.stream_turn_deltas(session, "build a plan", clarify_out=captured))
        self.assertEqual(chunks, [])
        self.assertEqual(captured, [clarify_payload])

    def test_stream_clarify_answer_calls_turns_answer_and_yields_deltas(self) -> None:
        events = [
            {"type": "text-delta", "delta": "Day 1: "},
            {"type": "text-delta", "delta": "Variables & Loops"},
            {"type": "finish"},
        ]
        session = MagicMock()
        session.turns.answer.return_value = _FakeStreamCM(events)

        chunks = list(
            mac.stream_clarify_answer(
                session,
                request_id="req_clarify_1",
                answers={"level": "Beginner"},
            )
        )
        self.assertEqual(chunks, ["Day 1: ", "Variables & Loops"])
        session.turns.answer.assert_called_once_with(
            request_id="req_clarify_1",
            action="answer",
            answers={"level": "Beginner"},
        )


if __name__ == "__main__":
    unittest.main()
