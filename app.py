import logging
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse

from core.api_analysis import analyze_transcript, answer_question
from core.transcriber import transcribe_all
from utils.audio_processor import cleanup_chunks, process_input

logger = logging.getLogger(__name__)
app = FastAPI(title="AI Video Assistant")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
MAX_VIDEO_DURATION_SECONDS = 5 * 60
MAX_TRANSCRIPT_LENGTH = 300_000


class AnalysisRequest(BaseModel):
    source: str = Field(min_length=1, max_length=2048)
    language: Literal["english", "hinglish"] = "english"


class ChatRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=MAX_TRANSCRIPT_LENGTH)
    question: str = Field(min_length=1, max_length=2000)


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(Path(__file__).parent / "public" / "index.html")


def _is_youtube_url(source: str) -> bool:
    parsed = urlparse(source)
    return (
        parsed.scheme in {"http", "https"}
        and parsed.hostname is not None
        and parsed.hostname.lower() in YOUTUBE_HOSTS
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
def analyze(request: AnalysisRequest) -> dict[str, str]:
    if not _is_youtube_url(request.source):
        raise HTTPException(
            status_code=400,
            detail="Enter a valid YouTube URL. Local file uploads are supported by the Windows app.",
        )

    chunks: list[str] = []
    try:
        chunks = process_input(
            request.source,
            max_duration_seconds=MAX_VIDEO_DURATION_SECONDS,
        )
        transcript = transcribe_all(chunks, language=request.language)
        if not transcript:
            raise RuntimeError("No speech was detected in the video.")
        return {
            "transcript": transcript,
            **analyze_transcript(transcript),
        }
    except Exception as error:
        logger.exception("Meeting analysis failed")
        raise HTTPException(status_code=502, detail=str(error)) from error
    finally:
        cleanup_chunks(chunks)


@app.post("/api/chat")
def chat(request: ChatRequest) -> dict[str, str]:
    try:
        return {"answer": answer_question(request.transcript, request.question)}
    except Exception as error:
        logger.exception("Meeting question failed")
        raise HTTPException(status_code=502, detail=str(error)) from error
