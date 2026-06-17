from __future__ import annotations

import json
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import feedparser


class NewsTool:
    SEARCH_TERMS = {
        "BTC": "Bitcoin OR BTC",
        "ETH": "Ethereum OR ETH",
        "BNB": "BNB OR Binance Coin",
    }

    FEEDS = [
        ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
        ("Cointelegraph", "https://cointelegraph.com/rss"),
    ]

    def fetch_news(self, asset: str, limit: int = 12) -> str:
        articles: list[dict[str, str]] = []
        query = quote_plus(self.SEARCH_TERMS.get(asset.upper(), asset))
        google_feed = (
            "https://news.google.com/rss/search?"
            f"q={query}+when:7d&hl=en-US&gl=US&ceid=US:en"
        )
        feeds = [*self.FEEDS, ("Google News", google_feed)]

        for source_name, url in feeds:
            parsed = feedparser.parse(url)
            for entry in parsed.entries:
                title = entry.get("title", "").strip()
                if asset.upper() not in title.upper() and source_name != "Google News":
                    continue
                published = entry.get("published") or entry.get("updated") or ""
                articles.append(
                    {
                        "title": title,
                        "source": source_name,
                        "published_at": published,
                        "url": entry.get("link", ""),
                    }
                )

        deduped: dict[str, dict[str, str]] = {}
        for article in articles:
            if article["title"]:
                deduped[article["title"]] = article

        sorted_articles = sorted(
            deduped.values(),
            key=lambda item: self._parse_date(item["published_at"]),
            reverse=True,
        )
        return json.dumps(sorted_articles[:limit])

    def _parse_date(self, raw_date: str) -> float:
        if not raw_date:
            return 0.0
        try:
            return parsedate_to_datetime(raw_date).timestamp()
        except (TypeError, ValueError, OverflowError):
            return 0.0
