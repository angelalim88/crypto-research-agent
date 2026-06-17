from io import BytesIO

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    HistoryItem,
    PDFRequest,
    ResearchRequest,
    ResearchResponse,
)
from app.services.chat_service import ChatService
from app.services.history_service import HistoryService
from app.services.report_service import ReportService
from app.services.llm_service import UpstreamLLMError
from app.services.pdf_service import PDFService

load_dotenv()

app = FastAPI(
    title="Crypto Research Agent",
    description="AI-powered crypto research platform for short-term decision support.",
    version="1.0.0",
)

report_service = ReportService()
history_service = HistoryService()
pdf_service = PDFService()
chat_service = ChatService(report_service.llm_service)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/research", response_model=ResearchResponse)
def generate_research(request: ResearchRequest) -> ResearchResponse:
    try:
        return report_service.generate_report(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UpstreamLLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive API boundary
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate research report: {exc}",
        ) from exc


@app.post("/chat", response_model=ChatResponse)
def follow_up_chat(request: ChatRequest) -> ChatResponse:
    try:
        answer = chat_service.answer(request.report, request.question)
        return ChatResponse(answer=answer)
    except UpstreamLLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/history", response_model=list[HistoryItem])
def get_history() -> list[HistoryItem]:
    return history_service.list_reports()


@app.get("/history/{history_id}", response_model=ResearchResponse)
def get_history_report(history_id: int) -> ResearchResponse:
    report = history_service.get_report(history_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return report


@app.post("/report/pdf")
def export_pdf(request: PDFRequest) -> StreamingResponse:
    pdf_bytes = pdf_service.build_report_pdf(request.report)
    filename = (
        f"research_report_{request.report.asset.value}_"
        f"{request.report.generated_at[:10].replace('-', '_')}.pdf"
    )
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
