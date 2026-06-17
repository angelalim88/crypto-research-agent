from __future__ import annotations

from app.models.schemas import MarketOverview, RiskAnalysis, SentimentAnalysis
from app.services.llm_service import LLMService


class RiskAgent:
    def __init__(self, llm_service: LLMService) -> None:
        self.llm_service = llm_service

    def analyze(
        self,
        asset: str,
        timeframe_label: str,
        market: MarketOverview,
        sentiment: SentimentAnalysis,
    ) -> RiskAnalysis:
        prompt = f"""
        You are assessing short-term crypto trading risk for {asset}.

        Timeframe: {timeframe_label}
        Current price: {market.current_price}
        24h change: {market.change_24h}
        7d change: {market.change_7d}
        Volume: {market.volume}
        Trend: {market.trend}
        Volatility score: {market.volatility_score}
        Momentum score: {market.momentum_score}

        Sentiment label: {sentiment.label}
        Sentiment score: {sentiment.score}
        Positive: {sentiment.positive_percent}
        Neutral: {sentiment.neutral_percent}
        Negative: {sentiment.negative_percent}

        Evaluate risk from price volatility, news sentiment, and market momentum.
        Risk score must be an integer from 0 to 100 where higher means riskier.
        Return one of: Low Risk, Medium Risk, High Risk.
        Include clear risk factors and a concise explanation.
        """
        return self.llm_service.invoke_structured_with_fallback(prompt, RiskAnalysis)
