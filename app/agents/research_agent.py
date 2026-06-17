from __future__ import annotations

import json
from typing import Any

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from openai import APIConnectionError, APIError, RateLimitError
from pydantic import BaseModel, Field

from app.models.schemas import ResearchRequest
from app.services.llm_service import LLMService, UpstreamLLMError
from app.tools.coingecko_tool import CoinGeckoTool
from app.tools.news_tool import NewsTool


class ResearchAgentResponse(BaseModel):
    agent_summary: str = Field(description="Concise summary of the collected market and news findings.")


class ResearchAgent:
    def __init__(self, llm_service: LLMService) -> None:
        self.llm_service = llm_service
        self.coingecko_tool = CoinGeckoTool()
        self.news_tool = NewsTool()

    def _build_tools(self) -> list[Any]:
        @tool
        def get_market_data(asset: str, timeframe: str) -> str:
            """Fetch crypto market data for a supported asset symbol such as BTC, ETH, or BNB and a timeframe such as 24h, 7d, or 30d."""
            return self.coingecko_tool.fetch_market_data(asset=asset, timeframe=timeframe)

        @tool
        def get_crypto_news(asset: str, limit: int = 12) -> str:
            """Fetch the latest crypto news headlines for a supported asset symbol such as BTC, ETH, or BNB."""
            return self.news_tool.fetch_news(asset=asset, limit=limit)

        return [get_market_data, get_crypto_news]

    def _build_agent(self, model_name: str):
        return create_agent(
            model=self.llm_service.get_chat_model(model_name=model_name),
            tools=self._build_tools(),
            system_prompt=(
                "You are a crypto research orchestrator. "
                "Always call both available tools exactly once before responding. "
                "Use the tool outputs as the source of truth and return a concise summary."
            ),
            response_format=ResearchAgentResponse,
            debug=False,
            name="crypto_research_agent",
        )

    def _extract_tool_payloads(
        self,
        messages: list[BaseMessage],
    ) -> tuple[dict[str, Any] | None, list[dict[str, Any]] | None]:
        market_data: dict[str, Any] | None = None
        news_data: list[dict[str, Any]] | None = None

        for message in messages:
            if not isinstance(message, ToolMessage):
                continue
            if message.name == "get_market_data":
                market_data = json.loads(str(message.content))
            elif message.name == "get_crypto_news":
                news_data = json.loads(str(message.content))

        return market_data, news_data

    def _extract_fallback_summary(self, messages: list[BaseMessage]) -> str:
        for message in reversed(messages):
            if isinstance(message, AIMessage):
                content = message.content
                if isinstance(content, str):
                    return content
                if isinstance(content, list):
                    text_parts = [
                        part.get("text", "")
                        for part in content
                        if isinstance(part, dict) and part.get("type") == "text"
                    ]
                    joined = " ".join(part for part in text_parts if part).strip()
                    if joined:
                        return joined
        return ""

    def run(self, request: ResearchRequest) -> dict[str, Any]:
        last_error: Exception | None = None
        result: dict[str, Any] | None = None
        payload = {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        f"Research {request.asset.value} for the next {request.timeframe_label}. "
                        f"Risk profile: {request.risk_profile.value}. "
                        "Collect market data and recent news first, then summarize what matters most."
                    ),
                }
            ]
        }
        for model_name in self.llm_service.candidate_models():
            try:
                agent = self._build_agent(model_name)
                result = agent.invoke(payload)
                break
            except (RateLimitError, APIConnectionError, APIError) as exc:
                last_error = exc
                continue

        if result is None:
            raise UpstreamLLMError(
                "OpenRouter request failed across all configured models. "
                "The primary free model may be rate-limited or temporarily unavailable."
            ) from last_error

        market_data, news_data = self._extract_tool_payloads(result.get("messages", []))

        if market_data is None or news_data is None:
            raise ValueError("The research agent did not collect complete data.")

        structured_response = result.get("structured_response")
        agent_summary = (
            structured_response.agent_summary
            if isinstance(structured_response, ResearchAgentResponse)
            else self._extract_fallback_summary(result.get("messages", []))
        )

        return {
            "agent_summary": agent_summary,
            "market_data": market_data,
            "news_data": news_data,
        }
