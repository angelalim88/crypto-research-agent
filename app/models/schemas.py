from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, computed_field


class AssetSymbol(str, Enum):
    BTC = "BTC"
    ETH = "ETH"
    BNB = "BNB"


class TimeframeValue(str, Enum):
    H24 = "24h"
    D7 = "7d"
    D30 = "30d"


class RiskProfileValue(str, Enum):
    CONSERVATIVE = "Conservative"
    MODERATE = "Moderate"
    AGGRESSIVE = "Aggressive"


class SentimentLabel(str, Enum):
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"


class RiskLevel(str, Enum):
    LOW = "Low Risk"
    MEDIUM = "Medium Risk"
    HIGH = "High Risk"


class RecommendationValue(str, Enum):
    BUY = "BUY"
    WAIT = "WAIT"
    AVOID = "AVOID"


class ResearchRequest(BaseModel):
    asset: AssetSymbol
    timeframe: TimeframeValue
    risk_profile: RiskProfileValue

    @computed_field
    @property
    def timeframe_label(self) -> str:
        mapping = {
            TimeframeValue.H24: "24 Hours",
            TimeframeValue.D7: "7 Days",
            TimeframeValue.D30: "30 Days",
        }
        return mapping[self.timeframe]


class Article(BaseModel):
    title: str
    source: str
    published_at: str
    url: str


class PricePoint(BaseModel):
    timestamp: str
    price: float


class PriceHistory(BaseModel):
    range_label: str
    points: list[PricePoint]


class MarketOverview(BaseModel):
    current_price: float
    change_24h: float
    change_7d: float
    volume: float
    trend: str
    volatility_score: int = Field(ge=0, le=100)
    momentum_score: int = Field(ge=0, le=100)


class NewsSummary(BaseModel):
    articles: list[Article]
    ai_summary: str


class SentimentAnalysis(BaseModel):
    positive_percent: int = Field(ge=0, le=100)
    neutral_percent: int = Field(ge=0, le=100)
    negative_percent: int = Field(ge=0, le=100)
    label: SentimentLabel
    score: int = Field(ge=0, le=100)
    reasoning: str


class RiskAnalysis(BaseModel):
    level: RiskLevel
    score: int = Field(ge=0, le=100)
    factors: list[str]
    explanation: str


class FinalRecommendation(BaseModel):
    executive_summary: str
    market_analysis: str
    news_analysis: str
    risk_analysis: str
    recommendation: RecommendationValue
    confidence: int = Field(ge=0, le=100)
    reasoning: str


class AIScores(BaseModel):
    sentiment_score: int = Field(ge=0, le=100)
    risk_score: int = Field(ge=0, le=100)
    momentum_score: int = Field(ge=0, le=100)
    confidence_score: int = Field(ge=0, le=100)


class ResearchResponse(BaseModel):
    generated_at: str
    asset: AssetSymbol
    timeframe: TimeframeValue
    risk_profile: RiskProfileValue
    market_overview: MarketOverview
    price_history: PriceHistory
    news_summary: NewsSummary
    sentiment_analysis: SentimentAnalysis
    risk_analysis: RiskAnalysis
    final_recommendation: FinalRecommendation
    ai_scores: AIScores
    agent_summary: str
    history_id: int | None = None

    @computed_field
    @property
    def timeframe_label(self) -> str:
        mapping = {
            TimeframeValue.H24: "24 Hours",
            TimeframeValue.D7: "7 Days",
            TimeframeValue.D30: "30 Days",
        }
        return mapping[self.timeframe]


class ChatRequest(BaseModel):
    question: str = Field(min_length=3)
    report: ResearchResponse


class ChatResponse(BaseModel):
    answer: str


class HistoryItem(BaseModel):
    id: int
    asset: AssetSymbol
    timestamp: str
    recommendation: RecommendationValue
    confidence: int
    executive_summary: str


class PDFRequest(BaseModel):
    report: ResearchResponse
