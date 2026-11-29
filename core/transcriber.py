import os
import requests
from pydub import AudioSegment
from dotenv import load_dotenv

load_dotenv()

# Sarvam's sync speech-to-text API rejects audio longer than 30s.
# We slice each chunk into 25s pieces (with a 5s safety margin) before sending.
SARVAM_PIECE_SECONDS = 25


SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"


def get_sarvam_config() -> tuple[str, str]:
    api_key = os.getenv("SARVAM_API_KEY")
    model = os.getenv("SARVAM_STT_MODEL", "saaras:v4")
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")
    return api_key, model


def _send_to_sarvam(piece_path: str, mode: str) -> str:
    """Send one ≤30s WAV file to Sarvam and return its transcript."""
    api_key, model = get_sarvam_config()
    headers = {"api-subscription-key": api_key}

    with open(piece_path, "rb") as f:
        files = {"file": (os.path.basename(piece_path), f, "audio/wav")}
        data = {"model": model, "mode": mode}
        response = requests.post(
            SARVAM_STT_URL,
            headers=headers,
            files=files,
            data=data,
            timeout=120,
        )

    if not response.ok:
        try:
            error_body = response.json()
        except requests.exceptions.JSONDecodeError:
            error_body = {}

        message = response.text
        if isinstance(error_body, dict):
            error = error_body.get("error")
            if isinstance(error, dict):
                message = error.get("message", message)
            else:
                message = error_body.get("detail", message)
        raise RuntimeError(
            f"Sarvam speech-to-text failed (HTTP {response.status_code}): {message}"
        )

    result = response.json()
    transcript = result.get("transcript")
    if not isinstance(transcript, str):
        raise RuntimeError("Sarvam returned a response without a transcript.")
    return transcript


def transcribe_chunk_sarvam(chunk_path: str, mode: str) -> str:
    """
    Sarvam sync API only accepts ≤30s audio. We split this chunk into
    25-second pieces, send each separately, and join the transcripts.
    """
    get_sarvam_config()

    audio = AudioSegment.from_wav(chunk_path)
    piece_ms = SARVAM_PIECE_SECONDS * 1000

    full_text = ""
    total_pieces = (len(audio) + piece_ms - 1) // piece_ms

    for i, start in enumerate(range(0, len(audio), piece_ms)):
        piece = audio[start: start + piece_ms]
        piece_path = f"{chunk_path}_sv_{i}.wav"
        piece.export(piece_path, format="wav")

        try:
            print(f"  Sarvam piece {i + 1}/{total_pieces} ...")
            full_text += _send_to_sarvam(piece_path, mode) + " "
        finally:
            if os.path.exists(piece_path):
                os.remove(piece_path)

    return full_text.strip()

   



def transcribe_chunk(chunk_path: str, language: str = "english") -> str:
    """Transcribe with Sarvam, translating Hinglish audio to English."""
    mode = "translate" if language.lower() == "hinglish" else "transcribe"
    return transcribe_chunk_sarvam(chunk_path, mode)


def transcribe_all(chunks: list, language: str = "english") -> str:

    full_transcript = "" 

    print("Using Sarvam AI for transcription.")

    for i, chunk in enumerate(chunks):  

        print(f"Transcribing chunk {i + 1}/{len(chunks)}...")

        text = transcribe_chunk(chunk, language=language)  

        full_transcript += text + " "  

    print("Transcription complete.")

    return full_transcript.strip()  