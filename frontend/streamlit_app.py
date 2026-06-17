from __future__ import annotations

import os
from datetime import datetime

import plotly.graph_objects as go
import requests
import streamlit as st
from dotenv import load_dotenv
from plotly.subplots import make_subplots

load_dotenv()

BACKEND_URL = os.getenv("STREAMLIT_BACKEND_URL", "http://localhost:8000")
TIMEFRAME_LABELS = ["24 Hours", "7 Days", "30 Days"]
RISK_PROFILES = ["Conservative", "Moderate", "Aggressive"]
ASSETS = ["BTC", "ETH", "BNB"]

st.set_page_config(
    page_title="Crypto Research Agent",
    page_icon=":bar_chart:",
    layout="wide",
)


def init_state() -> None:
    st.session_state.setdefault("latest_report", None)
    st.session_state.setdefault("chat_history", [])
    st.session_state.setdefault("pdf_bytes", None)


def timeframe_to_value(label: str) -> str:
    return {"24 Hours": "24h", "7 Days": "7d", "30 Days": "30d"}[label]


def money(value: float) -> str:
    return f"${value:,.2f}"


def percent(value: float) -> str:
    return f"{value:.2f}%"


def format_generated_at(value: str) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return value


def request_research(asset: str, timeframe_label: str, risk_profile: str) -> dict:
    payload = {
        "asset": asset,
        "timeframe": timeframe_to_value(timeframe_label),
        "risk_profile": risk_profile,
    }
    response = requests.post(f"{BACKEND_URL}/research", json=payload, timeout=180)
    response.raise_for_status()
    return response.json()


def request_pdf(report: dict) -> bytes:
    response = requests.post(
        f"{BACKEND_URL}/report/pdf",
        json={"report": report},
        timeout=120,
    )
    response.raise_for_status()
    return response.content


def fetch_history() -> list[dict]:
    response = requests.get(f"{BACKEND_URL}/history", timeout=30)
    response.raise_for_status()
    return response.json()


def fetch_history_detail(history_id: int) -> dict:
    response = requests.get(f"{BACKEND_URL}/history/{history_id}", timeout=60)
    response.raise_for_status()
    return response.json()


def ask_follow_up(report: dict, question: str) -> str:
    response = requests.post(
        f"{BACKEND_URL}/chat",
        json={"question": question, "report": report},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["answer"]


def build_price_chart(price_history: dict, asset: str) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=[point["timestamp"] for point in price_history["points"]],
            y=[point["price"] for point in price_history["points"]],
            mode="lines",
            name=asset,
            line={"color": "#ef4444", "width": 3},
            hovertemplate="%{x}<br>$%{y:,.2f}<extra></extra>",
        )
    )
    figure.update_layout(
        title=f"{asset} Price History ({price_history['range_label']})",
        template="plotly_dark",
        height=360,
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
        xaxis_title="Time",
        yaxis_title="Price (USD)",
    )
    return figure


def build_score_chart(ai_scores: dict) -> go.Figure:
    figure = make_subplots(
        rows=1,
        cols=4,
        specs=[[{"type": "indicator"}] * 4],
        subplot_titles=("Sentiment", "Risk", "Momentum", "Confidence"),
    )
    score_items = [
        ("Sentiment", ai_scores["sentiment_score"], "#22c55e"),
        ("Risk", ai_scores["risk_score"], "#f59e0b"),
        ("Momentum", ai_scores["momentum_score"], "#3b82f6"),
        ("Confidence", ai_scores["confidence_score"], "#ef4444"),
    ]
    for index, (_, value, color) in enumerate(score_items, start=1):
        figure.add_trace(
            go.Indicator(
                mode="gauge+number",
                value=value,
                number={"suffix": ""},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": color},
                    "bgcolor": "#111827",
                    "borderwidth": 1,
                    "bordercolor": "#374151",
                },
            ),
            row=1,
            col=index,
        )
    figure.update_layout(template="plotly_dark", height=280, margin={"l": 10, "r": 10, "t": 60, "b": 10})
    return figure


def render_report(report: dict) -> None:
    market = report["market_overview"]
    news = report["news_summary"]
    sentiment = report["sentiment_analysis"]
    risk = report["risk_analysis"]
    final = report["final_recommendation"]

    summary_col, action_col = st.columns([3, 1])
    summary_col.caption(
        f"Generated {format_generated_at(report['generated_at'])} | "
        f"Asset {report['asset']} | {report['timeframe_label']} | {report['risk_profile']}"
    )
    if action_col.button("Export PDF Report", use_container_width=True):
        try:
            st.session_state.pdf_bytes = request_pdf(report)
        except requests.RequestException as exc:
            st.error(f"Failed to export PDF: {exc}")

    if st.session_state.pdf_bytes:
        filename = (
            f"research_report_{report['asset']}_"
            f"{report['generated_at'][:10].replace('-', '_')}.pdf"
        )
        st.download_button(
            "Download PDF",
            data=st.session_state.pdf_bytes,
            file_name=filename,
            mime="application/pdf",
            use_container_width=True,
        )

    st.subheader("Market Overview")
    metric_cols = st.columns(5)
    metric_cols[0].metric("Current Price", money(market["current_price"]))
    metric_cols[1].metric("24h Change", percent(market["change_24h"]))
    metric_cols[2].metric("7d Change", percent(market["change_7d"]))
    metric_cols[3].metric("Volume", money(market["volume"]))
    metric_cols[4].metric("Trend", market["trend"])

    st.subheader("Price History")
    st.plotly_chart(build_price_chart(report["price_history"], report["asset"]), use_container_width=True)

    st.subheader("AI Scores")
    st.plotly_chart(build_score_chart(report["ai_scores"]), use_container_width=True)

    st.subheader("News Summary")
    st.write(news["ai_summary"])
    for article in news["articles"][:10]:
        st.markdown(f"- [{article['title']}]({article['url']})")
        st.caption(f"{article['source']} | {article['published_at']}")

    st.subheader("Sentiment Analysis")
    st.write(f"Overall sentiment: **{sentiment['label']}**")
    st.progress(sentiment["positive_percent"] / 100, text=f"Positive {sentiment['positive_percent']}%")
    st.progress(sentiment["neutral_percent"] / 100, text=f"Neutral {sentiment['neutral_percent']}%")
    st.progress(sentiment["negative_percent"] / 100, text=f"Negative {sentiment['negative_percent']}%")
    st.caption(f"Sentiment score: {sentiment['score']}/100")
    st.write(sentiment["reasoning"])

    st.subheader("Risk Analysis")
    risk_col1, risk_col2 = st.columns([1, 2])
    risk_col1.metric("Risk Level", risk["level"])
    risk_col1.metric("Risk Score", risk["score"])
    risk_col1.metric("Momentum Score", market["momentum_score"])
    risk_col2.write("Risk Factors")
    for factor in risk["factors"]:
        risk_col2.markdown(f"- {factor}")
    risk_col2.write(risk["explanation"])

    st.subheader("Final Recommendation")
    with st.container(border=True):
        st.markdown(f"## {final['recommendation']}")
        st.metric("Confidence", f"{final['confidence']}%")
        st.write(final["reasoning"])
        st.write("### Executive Summary")
        st.write(final["executive_summary"])
        st.write("### Market Analysis")
        st.write(final["market_analysis"])
        st.write("### News Analysis")
        st.write(final["news_analysis"])
        st.write("### Risk Analysis")
        st.write(final["risk_analysis"])

    with st.expander("Agent Trace Summary"):
        st.write(report["agent_summary"])


def render_chat_tab() -> None:
    st.subheader("Follow-Up Chat")
    if st.session_state.latest_report is None:
        st.info("Generate or load a report first to start asking follow-up questions.")
        return

    st.caption("This chat uses the latest generated report as context. It does not rerun the full research workflow.")
    for entry in st.session_state.chat_history:
        with st.chat_message(entry["role"]):
            st.write(entry["content"])

    question = st.chat_input("Ask a follow-up question about the current report")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Analyzing the saved report context..."):
                try:
                    answer = ask_follow_up(st.session_state.latest_report, question)
                except requests.RequestException as exc:
                    answer = f"Failed to get follow-up answer: {exc}"
                st.write(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})


def render_history_tab() -> None:
    st.subheader("Research History")
    sort_order = st.selectbox("Sort By", ["Newest First", "Oldest First"], key="history_sort")
    try:
        items = fetch_history()
    except requests.RequestException as exc:
        st.error(f"Failed to load history: {exc}")
        return

    if sort_order == "Oldest First":
        items = list(reversed(items))

    if not items:
        st.info("No reports saved yet. Generate your first report from the Research tab.")
        return

    for item in items:
        with st.container(border=True):
            top_col, summary_col = st.columns([1.1, 3])
            top_col.metric(item["asset"], item["recommendation"])
            top_col.caption(f"Confidence {item['confidence']}%")
            summary_col.write(f"**{format_generated_at(item['timestamp'])}**")
            summary_col.write(item["executive_summary"])
            if st.button("Open Report", key=f"history_{item['id']}"):
                try:
                    st.session_state.latest_report = fetch_history_detail(item["id"])
                    st.session_state.chat_history = []
                    st.session_state.pdf_bytes = None
                    st.success("Loaded report into the Research and Chat tabs.")
                except requests.RequestException as exc:
                    st.error(f"Failed to load report details: {exc}")


init_state()

st.title("Crypto Research Agent")
st.caption("Short-term crypto research platform powered by FastAPI, LangChain, and OpenRouter.")

with st.container(border=True):
    col1, col2, col3, col4 = st.columns([1, 1, 1, 1.2])
    asset = col1.selectbox("Asset", ASSETS)
    timeframe_label = col2.selectbox("Timeframe", TIMEFRAME_LABELS)
    risk_profile = col3.selectbox("Risk Profile", RISK_PROFILES)
    generate = col4.button("Generate Research", use_container_width=True, type="primary")

if generate:
    with st.spinner("Running market, news, sentiment, risk, and recommendation workflow..."):
        try:
            st.session_state.latest_report = request_research(asset, timeframe_label, risk_profile)
            st.session_state.chat_history = []
            st.session_state.pdf_bytes = None
        except requests.RequestException as exc:
            st.error(f"Failed to generate research: {exc}")

research_tab, chat_tab, history_tab = st.tabs(["Research", "Chat", "History"])

with research_tab:
    if st.session_state.latest_report is None:
        st.info("Generate a report to see market insights, charts, AI scores, and export options.")
    else:
        render_report(st.session_state.latest_report)

with chat_tab:
    render_chat_tab()

with history_tab:
    render_history_tab()
