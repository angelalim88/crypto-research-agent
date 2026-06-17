from __future__ import annotations

from app.models.schemas import Article, SentimentAnalysis
from app.services.llm_service import LLMService


class SentimentAgent:
    def __init__(self, llm_service: LLMService) -> None:
        self.llm_service = llm_service

    def analyze(self, asset: str, articles: list[Article]) -> SentimentAnalysis:
        headlines = "\n".join(
            [
                f"- {article.title} | {article.source} | {article.published_at}"
                for article in articles
            ]
        )
        prompt = (
            f"Analyze sentiment for {asset} using the following crypto news headlines.\n"
            "Return a balanced assessment and keep percentages internally consistent.\n\n"
            f"{headlines}"
        )
        return self.llm_service.invoke_structured_with_fallback(prompt, SentimentAnalysis)
