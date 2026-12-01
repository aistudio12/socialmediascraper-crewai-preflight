"""Integration tests run the actual CrewAI Flow and immutable stdio MCP server."""

import json
import os
import unittest
from unittest.mock import patch

os.environ["OTEL_SDK_DISABLED"] = "true"

from mcp import ClientSession
from social_preflight.main import SocialPreflightFlow, child_environment


class FlowTests(unittest.TestCase):
    def run_audited(self, inputs):
        calls = []
        real_call = ClientSession.call_tool

        async def audit(session, name, *args, **kwargs):
            calls.append(name)
            if name not in {"list_operations", "describe_operation", "preview_request"}:
                raise AssertionError("A non-planning tool was invoked")
            return await real_call(session, name, *args, **kwargs)

        with patch.object(ClientSession, "call_tool", audit):
            result = SocialPreflightFlow().kickoff(inputs=inputs)
        return result, calls

    def test_valid_request_reaches_human_review_without_execution(self):
        result, calls = self.run_audited({})
        self.assertEqual(result["status"], "ready_for_human_review")
        self.assertEqual(calls, ["list_operations", "describe_operation", "preview_request"])
        self.assertFalse(result["execution_performed"])
        self.assertEqual(result["paid_queries"], 0)
        self.assertTrue(result["review_required"])
        self.assertIn("preview_request", result)
        self.assertEqual(result["website"], "https://socialmediascraper.org/")
        print("PREFLIGHT_EXAMPLE=" + json.dumps(result))

    def test_missing_required_url_becomes_needs_input(self):
        result, calls = self.run_audited({"parameters": {}})
        self.assertEqual(result["status"], "needs_input")
        self.assertEqual(result["failed_tool"], "preview_request")
        self.assertTrue(result["validation_errors"])
        self.assertNotIn("execute_request", calls)
        self.assertTrue(result["review_required"])

    def test_empty_goal_stops_before_mcp_process(self):
        with patch("social_preflight.main.stdio_client", side_effect=AssertionError("MCP must not start")):
            with self.assertRaisesRegex(ValueError, "research goal"):
                SocialPreflightFlow().kickoff(inputs={"research_goal": " "})

    def test_child_does_not_inherit_unrelated_api_secrets_or_paid_opt_in(self):
        with patch.dict(os.environ, {"EXAMPLE_API_KEY": "dummy-test-value",
                                    "SOCIALMEDIASCRAPER_API_KEY": "dummy-test-value",
                                    "SOCIALMEDIASCRAPER_ENABLE_PAID_REQUESTS": "true",
                                    "SOCIALMEDIASCRAPER_PROCESS_BUDGET_USD": "99"}):
            env = child_environment()
        self.assertNotIn("EXAMPLE_API_KEY", env)
        self.assertNotIn("SOCIALMEDIASCRAPER_API_KEY", env)
        self.assertEqual(env["SOCIALMEDIASCRAPER_ENABLE_PAID_REQUESTS"], "false")
        self.assertEqual(env["SOCIALMEDIASCRAPER_PROCESS_BUDGET_USD"], "0")


if __name__ == "__main__":
    unittest.main()
