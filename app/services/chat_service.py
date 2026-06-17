from __future__ import annotations

import json

from app.models.schemas import ResearchResponse
from app.services.llm_service import LLMService


class ChatService:
    def __init__(self, llm_service: LLMService) -> None:
        self.llm_service = llm_service

    def answer(self, report: ResearchResponse, question: str) -> str:
        context = json.dumps(report.model_dump(mode="json"), indent=2)
        prompt = f"""
        You are a follow-up analyst for a crypto research platform.
        Answer the user's question using only the report context below.
        Do not run new research, do not invent new market data, and be explicit when the report does not contain enough information.

        Report context:
        {context}

        User question:
        {question}
        """
        return self.llm_service.invoke_chat_with_fallback(prompt)
