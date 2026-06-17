from __future__ import annotations

import json
from statistics import mean
from datetime import datetime, timezone

import requests


class CoinGeckoTool:
    ASSET_MAP = {
        "BTC": "bitcoin",
        "ETH": "ethereum",
        "BNB": "binancecoin",
    }

    def fetch_market_data(self, asset: str, timeframe: str) -> str:
        coin_id = self.ASSET_MAP.get(asset.upper())
        if not coin_id:
            raise ValueError(f"Unsupported asset: {asset}")

        market_response = requests.get(
            "https://api.coingecko.com/api/v3/coins/markets",
            params={
                "vs_currency": "usd",
                "ids": coin_id,
                "price_change_percentage": "7d,30d",
            },
            timeout=20,
        )
        market_response.raise_for_status()
        market_payload = market_response.json()
        if not market_payload:
            raise ValueError(f"No market data found for asset: {asset}")

        market = market_payload[0]
        history_days = "30" if timeframe == "30d" else "7"
        chart_response = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": history_days},
            timeout=20,
        )
        chart_response.raise_for_status()
        prices = [entry[1] for entry in chart_response.json().get("prices", [])]
        if len(prices) < 2:
            raise ValueError(f"Insufficient historical data for asset: {asset}")

        average_price = mean(prices)
        max_price = max(prices)
        min_price = min(prices)
        volatility_ratio = 0.0 if average_price == 0 else (max_price - min_price) / average_price
        volatility_score = min(100, round(volatility_ratio * 100))

        change_24h = float(market.get("price_change_percentage_24h") or 0.0)
        change_7d = float(market.get("price_change_percentage_7d_in_currency") or 0.0)
        momentum_score = round(max(0.0, min(100.0, 50 + (change_24h * 2.5) + (change_7d * 1.5))))

        trend = "Sideways"
        if change_24h > 1 and change_7d > 0:
            trend = "Bullish"
        elif change_24h < -1 and change_7d < 0:
            trend = "Bearish"

        return json.dumps(
            {
                "current_price": float(market["current_price"]),
                "change_24h": change_24h,
                "change_7d": change_7d,
                "volume": float(market["total_volume"]),
                "trend": trend,
                "volatility_score": volatility_score,
                "momentum_score": momentum_score,
            }
        )

    def fetch_price_history(self, asset: str, timeframe: str) -> list[dict[str, float | str]]:
        coin_id = self.ASSET_MAP.get(asset.upper())
        if not coin_id:
            raise ValueError(f"Unsupported asset: {asset}")

        days_map = {"24h": "1", "7d": "7", "30d": "30"}
        days = days_map.get(timeframe)
        if not days:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        response = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days},
            timeout=20,
        )
        response.raise_for_status()
        prices = response.json().get("prices", [])
        return [
            {
                "timestamp": datetime.fromtimestamp(
                    entry[0] / 1000,
                    tz=timezone.utc,
                ).isoformat(),
                "price": float(entry[1]),
            }
            for entry in prices
        ]
