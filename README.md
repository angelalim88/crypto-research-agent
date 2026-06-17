# Crypto Research Agent

Crypto Research Agent is a full-stack AI portfolio project that helps users evaluate whether a crypto asset is worth buying in the short term. It combines live market data, recent crypto news, LLM-based sentiment analysis, risk evaluation, and a final recommendation inside a FastAPI + Streamlit app.

![Crypto Research Agent V2](./crypto%20research%20v2%20-%20research.png)

## Features

- FastAPI backend for research generation, follow-up chat, PDF export, and history APIs
- Streamlit dashboard with research, chat, and history tabs
- Plotly price history line chart for 24 hours, 7 days, and 30 days
- Plotly AI score gauges for sentiment, risk, momentum, and confidence
- LangChain tool-calling orchestrator for market and news collection
- OpenRouter integration with default-model preference plus fallback handling
- CoinGecko market data integration
- RSS-based crypto news aggregation from CoinDesk, Cointelegraph, and Google News
- SQLite persistence for local research history
- ReportLab PDF export for portfolio-ready reports

## Tech Stack

- Frontend: Streamlit
- Backend: FastAPI
- AI orchestration: LangChain 1.x
- LLM provider: OpenRouter
- Market data: CoinGecko API
- News sources: CoinDesk RSS, Cointelegraph RSS, Google News RSS
- Local persistence: SQLite
- Visualization: Plotly
- PDF export: ReportLab

## Project Structure

```text
app/
├── main.py
├── agents/
│   ├── research_agent.py
│   ├── sentiment_agent.py
│   ├── risk_agent.py
│   └── recommendation_agent.py
├── tools/
│   ├── coingecko_tool.py
│   ├── news_tool.py
│   └── sentiment_tool.py
├── services/
│   ├── chat_service.py
│   ├── history_service.py
│   ├── llm_service.py
│   ├── pdf_service.py
│   └── report_service.py
├── models/
│   └── schemas.py
frontend/
└── streamlit_app.py
crypto research v2 - research.png
requirements.txt
README.md
```

## Setup

1. Create and activate a virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Copy environment variables.

```bash
cp .env.example .env
```

4. Add your `OPENROUTER_API_KEY` to `.env`.

## Run The App

Start the FastAPI backend:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Start the Streamlit frontend in another terminal:

```bash
streamlit run frontend/streamlit_app.py
```

Then open `http://localhost:8501`.

## Dashboard Tabs

- `Research`: generate a fresh report, view market metrics, price chart, AI score gauges, sentiment, risk analysis, and the final recommendation
- `Chat`: ask follow-up questions using the latest generated report as context without rerunning the full workflow
- `History`: browse locally saved reports, sorted by timestamp, and reopen any saved result

## API Endpoints

- `GET /health` - health check
- `POST /research` - generate a crypto research report
- `POST /chat` - ask a follow-up question using an existing report as context
- `GET /history` - list previous saved reports
- `GET /history/{id}` - load a saved report
- `POST /report/pdf` - generate a PDF from a report payload

Example request body:

```json
{
  "asset": "BTC",
  "timeframe": "7d",
  "risk_profile": "Moderate"
}
```

## How It Works

1. The research agent uses LangChain tool calling to collect CoinGecko market data and crypto news.
2. The sentiment agent scores the collected headlines as Positive, Neutral, or Negative.
3. The risk agent evaluates volatility, sentiment, and momentum.
4. The recommendation agent generates the final short-term research report.
5. The report is saved locally to SQLite for history browsing.
6. Streamlit displays the report, chart visualizations, follow-up chat, and PDF export options.

## Notes

- The LLM layer prefers the configured default OpenRouter model first, then retries with another available free model, then falls back to `openrouter/auto`.
- CoinGecko and RSS feeds are public data sources, so responses may vary based on rate limits and feed freshness.
- Research history is stored locally in `data/research_history.db`, which is intentionally ignored from git.
- This project is intended for educational and portfolio use, not financial advice.
