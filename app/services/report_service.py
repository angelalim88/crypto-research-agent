from __future__ import annotations

from datetime import datetime, timezone

from app.agents.recommendation_agent import RecommendationAgent
from app.agents.research_agent import ResearchAgent
from app.agents.risk_agent import RiskAgent
from app.agents.sentiment_agent import SentimentAgent
from app.models.schemas import (
    AIScores,
    Article,
    MarketOverview,
    NewsSummary,
    PriceHistory,
    PricePoint,
    ResearchRequest,
    ResearchResponse,
)
from app.services.history_service import HistoryService
from app.services.llm_service import LLMService
from app.tools.coingecko_tool import CoinGeckoTool
from app.tools.sentiment_tool import SentimentTool


class ReportService:
    def __init__(self) -> None:
        self.llm_service = LLMService()
        self.research_agent = ResearchAgent(self.llm_service)
        self.sentiment_agent = SentimentAgent(self.llm_service)
        self.risk_agent = RiskAgent(self.llm_service)
        self.recommendation_agent = RecommendationAgent(self.llm_service)
        self.sentiment_tool = SentimentTool()
        self.coingecko_tool = CoinGeckoTool()
        self.history_service = HistoryService()

    def generate_report(self, request: ResearchRequest) -> ResearchResponse:
        if not self.llm_service.api_key:
            raise ValueError("OPENROUTER_API_KEY is not configured.")

        research_result = self.research_agent.run(request)
        market = MarketOverview(**research_result["market_data"])
        articles = [Article(**article) for article in research_result["news_data"]]
        price_history = PriceHistory(
            range_label=request.timeframe_label,
            points=[
                PricePoint(**point)
                for point in self.coingecko_tool.fetch_price_history(
                    request.asset.value,
                    request.timeframe.value,
                )
            ],
        )

        sentiment = self.sentiment_agent.analyze(request.asset.value, articles)
        sentiment = self.sentiment_tool.normalize(sentiment)

        news_summary = NewsSummary(
            articles=articles,
            ai_summary=self.sentiment_tool.summarize_news(
                asset=request.asset.value,
                articles=articles,
                sentiment_reasoning=sentiment.reasoning,
            ),
        )

        risk = self.risk_agent.analyze(
            asset=request.asset.value,
            timeframe_label=request.timeframe_label,
            market=market,
            sentiment=sentiment,
        )

        recommendation = self.recommendation_agent.recommend(
            asset=request.asset.value,
            timeframe_label=request.timeframe_label,
            risk_profile=request.risk_profile.value,
            market=market,
            news_summary=news_summary,
            sentiment=sentiment,
            risk=risk,
        )

        report = ResearchResponse(
            generated_at=datetime.now(timezone.utc).isoformat(),
            asset=request.asset,
            timeframe=request.timeframe,
            risk_profile=request.risk_profile,
            market_overview=market,
            price_history=price_history,
            news_summary=news_summary,
            sentiment_analysis=sentiment,
            risk_analysis=risk,
            final_recommendation=recommendation,
            ai_scores=AIScores(
                sentiment_score=sentiment.score,
                risk_score=risk.score,
                momentum_score=market.momentum_score,
                confidence_score=recommendation.confidence,
            ),
            agent_summary=research_result["agent_summary"],
        )
        report.history_id = self.history_service.save_report(report)
        return report
