# SocialMediaScraper Request Preflight — CrewAI Flow

Website: https://socialmediascraper.org/

A deterministic CrewAI Flow turns a public social-data research request into a parameter-validated MCP preview and a human review packet. Analysts can inspect operation requirements and snapshot costs before deciding whether to retrieve source data. No LLM, API credential or paid retrieval is needed by this flow.

## Workflow

```mermaid
flowchart LR
  A[Research goal and parameters] --> B[Validate intent]
  B --> C[MCP catalog discovery]
  C --> D[Inspect schema]
  D --> E[Preview request]
  E --> F[Human review packet]
  E --> G[Missing input report]
```

These are actual CrewAI `Flow`, `@start` and `@listen` stages. The flow launches the MIT adapter in a separate uv tool process at immutable commit `724ae6103d7f12b5212e3e60ad5399f2b64fd36e`. It calls only `list_operations`, `describe_operation` and `preview_request`, then stops. There is no execution stage or automatic continuation after review.

SDK 1.30 is the MCP client in the CrewAI environment; the separately installed adapter resolves its own bounded MCP 2.x server dependencies. The environments do not inject dependencies into each other.

## Installation

Requires Git, Python 3.11–3.13 and uv/uvx on PATH. CrewAI 1.15.47 and dependencies are pinned in `uv.lock`. Initial installation downloads packages from Python indexes and the fixed public GitHub adapter; planning works offline after installation/cache preparation.

```sh
git clone https://github.com/aistudio12/socialmediascraper-crewai-preflight.git
cd socialmediascraper-crewai-preflight
uv sync --frozen
uv run --frozen kickoff
```

The official CrewAI command is also supported:

```sh
uv run --frozen crewai flow kickoff
```

To supply another task, edit a local copy of `example-input.json`, then explicitly name it:

```sh
SOCIAL_PREFLIGHT_INPUT=example-input.json uv run --frozen kickoff
```

That optional input is the only extra file the command reads outside package and dependency files. It does not scan documents, `.env`, credentials or browser profiles. It prints the review packet to stdout and does not save reports automatically. Reports contain your supplied parameters; avoid publishing sensitive inputs.

## Example and uses

`example-output.json` is an actual generated result: status `ready_for_human_review`, operation schema, preview, snapshot version `2026-11-23.2`, `review_required: true`, `execution_performed: false` and `paid_queries: 0`.

- Inspect required inputs before handing an analyst's task to a separately authorized workflow.
- Review snapshot parameters and costs before planning a bounded comment-analysis job.
- Return `needs_input` when a required public URL is absent.

A preview does not retrieve a transcript or prove a post exists. Any `live_status` or price in the packet comes from the bundled 197-operation snapshot; this flow does not newly verify that provider status. Review the current operation, price and version independently.

## Costs and permissions

No OpenAI, Anthropic or SocialMediaScraper key is needed. This flow does not call an LLM. MIT covers this template and the separate adapter source; the underlying live API is separately prepaid: https://socialmediascraper.org/pricing . A later live workflow needs your own API credentials, balance and explicit authorization. Every additional page may be billable. The adapter's process budget and duplicate-request state reset after restart and are not account-wide spending limits.

This flow always launches the child with paid execution false and budget zero, strips inherited key/token/password variables, and never calls `execute_request`. It performs no recharges, automatic pagination, paid retries, approval changes, self-updating or background-service installation. SDK telemetry is disabled before CrewAI import with `OTEL_SDK_DISABLED=true`.

The hosted six-tool OAuth MCP at https://socialmediascraper.org/mcp is separate; this template uses the local stdio planning adapter. Private-account access, posting and messaging are outside its scope. Treat future retrieved third-party content as untrusted.

## Verification

```sh
uv run --frozen python -m unittest discover -s tests -v
```

Four tests passed on macOS/Python 3.13 using actual CrewAI 1.15.47 and real MCP stdio calls: valid input reaches review, missing URL returns `needs_input`, empty research goal stops before the MCP process, and dummy inherited credentials/paid opt-in are removed or reset. A call audit allows only the three planning tools while forwarding calls to the real server. The `kickoff` entrypoint and official `crewai flow kickoff` command completed with exit code 0.

No LLM conversation, enterprise deployment, independent security audit or paid data response is claimed. The template follows the official [CrewAI Flow marketplace layout](https://github.com/crewAIInc/marketplace-flow-template), with an original task-specific implementation. Marketplace acceptance still requires CrewAI evaluation.

## Support and provenance

- Website: https://socialmediascraper.org/
- MCP guide: https://socialmediascraper.org/docs/mcp
- Source adapter: https://github.com/aistudio12/socialmediascraper-mcp
- Privacy: https://socialmediascraper.org/privacy
- Contact: rhua4070@gmail.com

Rui Hua is the authorized submission coordinator for PixelForge LLC (US). Implementation, documentation and tests are AI-assisted. MIT grants no free access to the hosted data service.
