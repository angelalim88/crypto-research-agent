from __future__ import annotations

from app.models.schemas import (
    FinalRecommendation,
    MarketOverview,
    NewsSummary,
    RiskAnalysis,
    SentimentAnalysis,
)
from app.services.llm_service import LLMService


class RecommendationAgent:
    def __init__(self, llm_service: LLMService) -> None:
        self.llm_service = llm_service

    def recommend(
        self,
        asset: str,
        timeframe_label: str,
        risk_profile: str,
        market: MarketOverview,
        news_summary: NewsSummary,
        sentiment: SentimentAnalysis,
        risk: RiskAnalysis,
    ) -> FinalRecommendation:
        prompt = f"""
        Create a short-term crypto research recommendation for {asset}.

        User risk profile: {risk_profile}
        Time horizon: {timeframe_label}

        Market:
        - Price: {market.current_price}
        - 24h change: {market.change_24h}
        - 7d change: {market.change_7d}
        - Volume: {market.volume}
        - Trend: {market.trend}
        - Volatility score: {market.volatility_score}
        - Momentum score: {market.momentum_score}

        News summary:
        {news_summary.ai_summary}

        Sentiment:
        - Label: {sentiment.label}
        - Score: {sentiment.score}
        - Positive: {sentiment.positive_percent}
        - Neutral: {sentiment.neutral_percent}
        - Negative: {sentiment.negative_percent}

        Risk:
        - Level: {risk.level}
        - Factors: {", ".join(risk.factors)}
        - Explanation: {risk.explanation}

        Return a final recommendation using only BUY, WAIT, or AVOID.
        Confidence must be an integer from 0 to 100.
        """
        return self.llm_service.invoke_structured_with_fallback(prompt, FinalRecommendation)
