from __future__ import annotations

from app.models.schemas import Article, SentimentAnalysis, SentimentLabel


class SentimentTool:
    def normalize(self, sentiment: SentimentAnalysis) -> SentimentAnalysis:
        total = (
            sentiment.positive_percent
            + sentiment.neutral_percent
            + sentiment.negative_percent
        )
        if total == 100:
            return sentiment
        if total <= 0:
            sentiment.positive_percent = 0
            sentiment.neutral_percent = 100
            sentiment.negative_percent = 0
            sentiment.label = SentimentLabel.NEUTRAL
            sentiment.score = 50
            return sentiment

        sentiment.positive_percent = round(sentiment.positive_percent / total * 100)
        sentiment.neutral_percent = round(sentiment.neutral_percent / total * 100)
        sentiment.negative_percent = max(
            0,
            100 - sentiment.positive_percent - sentiment.neutral_percent,
        )
        return sentiment

    def summarize_news(
        self,
        asset: str,
        articles: list[Article],
        sentiment_reasoning: str,
    ) -> str:
        if not articles:
            return f"No recent news found for {asset}."
        headline_preview = "; ".join(article.title for article in articles[:4])
        return (
            f"Recent {asset} coverage is centered on: {headline_preview}. "
            f"Overall news interpretation: {sentiment_reasoning}"
        )
