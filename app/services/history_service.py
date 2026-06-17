from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app.models.schemas import HistoryItem, ResearchResponse


class HistoryService:
    def __init__(self, db_path: str = "data/research_history.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS research_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asset TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    recommendation TEXT NOT NULL,
                    confidence INTEGER NOT NULL,
                    executive_summary TEXT NOT NULL,
                    report_json TEXT NOT NULL
                )
                """
            )

    def save_report(self, report: ResearchResponse) -> int:
        payload = report.model_dump(mode="json")
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO research_history (
                    asset, timestamp, recommendation, confidence, executive_summary, report_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    report.asset.value,
                    report.generated_at,
                    report.final_recommendation.recommendation.value,
                    report.final_recommendation.confidence,
                    report.final_recommendation.executive_summary,
                    json.dumps(payload),
                ),
            )
            return int(cursor.lastrowid)

    def list_reports(self) -> list[HistoryItem]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, asset, timestamp, recommendation, confidence, executive_summary
                FROM research_history
                ORDER BY timestamp DESC
                """
            ).fetchall()

        return [
            HistoryItem(
                id=int(row["id"]),
                asset=row["asset"],
                timestamp=row["timestamp"],
                recommendation=row["recommendation"],
                confidence=int(row["confidence"]),
                executive_summary=row["executive_summary"],
            )
            for row in rows
        ]

    def get_report(self, history_id: int) -> ResearchResponse | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT report_json FROM research_history WHERE id = ?",
                (history_id,),
            ).fetchone()

        if row is None:
            return None

        return ResearchResponse.model_validate_json(row["report_json"])
