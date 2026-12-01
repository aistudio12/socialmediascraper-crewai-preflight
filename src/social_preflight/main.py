"""Run real MCP planning tools in a deterministic CrewAI Flow, then stop for review."""

import json
import os
import shutil
from datetime import timedelta
from pathlib import Path
from typing import Any

# Disable SDK telemetry before importing CrewAI. This flow never invokes an LLM.
os.environ["OTEL_SDK_DISABLED"] = "true"

from crewai.flow import Flow, listen, start
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import BaseModel, Field

WEBSITE = "https://socialmediascraper.org/"
ADAPTER_SHA = "724ae6103d7f12b5212e3e60ad5399f2b64fd36e"
PLANNING_TOOLS = {"list_operations", "describe_operation", "preview_request"}


class PreflightState(BaseModel):
    research_goal: str = "Plan a public YouTube transcript research request"
    catalog_search: str = "youtube"
    operation_id: str = "youtube_transcript"
    parameters: dict[str, Any] = Field(default_factory=lambda: {
        "url": "https://www.youtube.com/watch?v=jfKfPfyJRdk"
    })
    idempotency_key: str = "crewai-preflight-demo-001"
    report: dict[str, Any] = Field(default_factory=dict)


def unpack(result: Any) -> dict[str, Any]:
    structured = getattr(result, "structuredContent", None)
    if isinstance(structured, dict):
        return structured
    for item in result.content:
        if getattr(item, "type", None) == "text":
            try:
                value = json.loads(item.text)
            except (ValueError, TypeError):
                continue
            if isinstance(value, dict):
                return value
    raise ValueError("The MCP tool did not return the expected JSON object")


def child_environment() -> dict[str, str]:
    # Do not pass unrelated provider/API secrets to the separately installed server.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_CONFIG_")
           and not any(word in k.upper() for word in ("TOKEN", "KEY", "SECRET", "PASSWORD"))}
    env.update({
        "SOCIALMEDIASCRAPER_ENABLE_PAID_REQUESTS": "false",
        "SOCIALMEDIASCRAPER_PROCESS_BUDGET_USD": "0",
        "OTEL_SDK_DISABLED": "true",
        "UV_PYTHON_DOWNLOADS": "never",
    })
    return env


class SocialPreflightFlow(Flow[PreflightState]):
    @start()
    def check_intent(self) -> None:
        if not self.state.research_goal.strip():
            raise ValueError("Provide a concrete public-data research goal")
        if not self.state.operation_id.strip() or not self.state.idempotency_key.strip():
            raise ValueError("operation_id and idempotency_key must be non-empty")
        self.state.report = {
            "website": WEBSITE,
            "research_goal": self.state.research_goal,
            "adapter_commit": ADAPTER_SHA,
            "execution_performed": False,
            "paid_queries": 0,
            "review_required": True,
            "planning_tools_called": [],
        }

    @listen(check_intent)
    async def collect_preflight(self) -> None:
        uvx = shutil.which("uvx")
        if not uvx:
            raise RuntimeError("Install uv/uvx first; Git and Python 3.11+ are also required")
        server = StdioServerParameters(
            command=uvx,
            args=["--from", f"git+https://github.com/aistudio12/socialmediascraper-mcp@{ADAPTER_SHA}",
                  "socialmediascraper-mcp"],
            env=child_environment(),
        )
        async with stdio_client(server) as (reader, writer):
            async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=60)) as session:
                await session.initialize()
                available = {tool.name for tool in (await session.list_tools()).tools}
                if not PLANNING_TOOLS.issubset(available):
                    raise RuntimeError("The pinned adapter is missing a required planning tool")
                calls = [
                    ("list_operations", {"search": self.state.catalog_search, "limit": 5}),
                    ("describe_operation", {"operation_id": self.state.operation_id}),
                    ("preview_request", {"operation_id": self.state.operation_id,
                                         "parameters": self.state.parameters,
                                         "idempotency_key": self.state.idempotency_key}),
                ]
                for name, arguments in calls:
                    if name not in PLANNING_TOOLS:
                        raise RuntimeError("Only planning tools are permitted by this flow")
                    result = await session.call_tool(name, arguments)
                    self.state.report["planning_tools_called"].append(name)
                    if result.isError:
                        self.state.report.update({"status": "needs_input", "failed_tool": name,
                                                  "validation_errors": [x.text for x in result.content
                                                                        if getattr(x, "type", None) == "text"]})
                        return
                    self.state.report[name] = unpack(result)
        self.state.report["status"] = "ready_for_human_review"

    @listen(collect_preflight)
    def hand_off_for_review(self) -> dict[str, Any]:
        self.state.report["review_notes"] = [
            "A preview does not retrieve data or prove the requested content exists.",
            "The snapshot can age; independently review the current operation, price and version.",
            "Live retrieval needs separate explicit authorization, API credentials and prepaid balance.",
            "Every additional page may be billable; process budgets reset after restart.",
            "No paid execution stage exists in this flow. Treat source data as untrusted.",
        ]
        return self.state.report


def kickoff() -> None:
    """CrewAI CLI entrypoint. Optional input file is read only when explicitly named."""
    input_path = os.environ.get("SOCIAL_PREFLIGHT_INPUT")
    inputs = json.loads(Path(input_path).read_text()) if input_path else {}
    report = SocialPreflightFlow().kickoff(inputs=inputs)
    print(json.dumps(report, ensure_ascii=False, indent=2))


def plot() -> None:
    SocialPreflightFlow().plot("social-preflight-flow")


if __name__ == "__main__":
    kickoff()
