from __future__ import annotations

from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from app.models.schemas import ResearchResponse


class PDFService:
    def build_report_pdf(self, report: ResearchResponse) -> bytes:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        buffer = BytesIO()
        document = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=0.7 * inch,
            rightMargin=0.7 * inch,
            topMargin=0.7 * inch,
            bottomMargin=0.7 * inch,
        )
        styles = getSampleStyleSheet()
        title_style = styles["Title"]
        section_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#b91c1c"),
            spaceAfter=8,
        )
        body_style = styles["BodyText"]
        body_style.leading = 15

        story = [
            Paragraph(self._safe(f"Crypto Research Report: {report.asset.value}"), title_style),
            Spacer(1, 0.12 * inch),
            Paragraph(self._safe(f"Generated: {report.generated_at}"), body_style),
            Paragraph(self._safe(f"Timeframe: {report.timeframe_label}"), body_style),
            Paragraph(self._safe(f"Risk Profile: {report.risk_profile.value}"), body_style),
            Spacer(1, 0.2 * inch),
        ]

        market_data = [
            ["Current Price", f"${report.market_overview.current_price:,.2f}"],
            ["24h Change", f"{report.market_overview.change_24h:.2f}%"],
            ["7d Change", f"{report.market_overview.change_7d:.2f}%"],
            ["Volume", f"${report.market_overview.volume:,.0f}"],
            ["Trend", report.market_overview.trend],
        ]
        story.extend(self._section("Market Overview", market_data, section_style, body_style))

        news_lines = [
            self._safe(f"{article.title} ({article.source}, {article.published_at})")
            for article in report.news_summary.articles[:10]
        ]
        story.extend(
            self._rich_section(
                "News Summary",
                [self._safe(report.news_summary.ai_summary), *news_lines],
                section_style,
                body_style,
            )
        )

        sentiment_lines = [
            self._safe(f"Overall sentiment: {report.sentiment_analysis.label.value}"),
            self._safe(f"Positive: {report.sentiment_analysis.positive_percent}%"),
            self._safe(f"Neutral: {report.sentiment_analysis.neutral_percent}%"),
            self._safe(f"Negative: {report.sentiment_analysis.negative_percent}%"),
            self._safe(f"Sentiment score: {report.sentiment_analysis.score}/100"),
            self._safe(report.sentiment_analysis.reasoning),
        ]
        story.extend(self._rich_section("Sentiment Analysis", sentiment_lines, section_style, body_style))

        risk_lines = [
            self._safe(f"Risk level: {report.risk_analysis.level.value}"),
            self._safe(f"Risk score: {report.risk_analysis.score}/100"),
            self._safe(f"Risk factors: {', '.join(report.risk_analysis.factors)}"),
            self._safe(report.risk_analysis.explanation),
        ]
        story.extend(self._rich_section("Risk Analysis", risk_lines, section_style, body_style))

        recommendation_lines = [
            self._safe(f"Recommendation: {report.final_recommendation.recommendation.value}"),
            self._safe(f"Confidence: {report.final_recommendation.confidence}%"),
            self._safe(report.final_recommendation.reasoning),
            self._safe(f"Executive Summary: {report.final_recommendation.executive_summary}"),
            self._safe(f"Market Analysis: {report.final_recommendation.market_analysis}"),
            self._safe(f"News Analysis: {report.final_recommendation.news_analysis}"),
            self._safe(f"Risk Analysis: {report.final_recommendation.risk_analysis}"),
        ]
        story.extend(
            self._rich_section("Final Recommendation", recommendation_lines, section_style, body_style)
        )

        document.build(story)
        return buffer.getvalue()

    def _section(
        self,
        title: str,
        rows: list[list[str]],
        section_style: Any,
        body_style: Any,
    ) -> list:
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

        table = Table(rows, colWidths=[2 * inch, 3.7 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return [Paragraph(title, section_style), table, Spacer(1, 0.2 * inch)]

    def _rich_section(
        self,
        title: str,
        lines: list[str],
        section_style: Any,
        body_style: Any,
    ) -> list:
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, Spacer

        blocks: list = [Paragraph(title, section_style)]
        for line in lines:
            blocks.append(Paragraph(line, body_style))
            blocks.append(Spacer(1, 0.08 * inch))
        blocks.append(Spacer(1, 0.12 * inch))
        return blocks

    def _safe(self, text: str) -> str:
        return escape(text)
