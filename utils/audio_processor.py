import os
import shutil
import tempfile
import yt_dlp
import imageio_ffmpeg
from pydub import AudioSegment
from pathlib import Path

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
AudioSegment.converter = FFMPEG_EXE

DOWNLOAD_DIR = os.environ.get(
    "AI_VIDEO_DOWNLOAD_DIR",
    str(Path(tempfile.gettempdir()) / "ai-video-assistant" / "downloades"),
)
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def _remove_download_job(path: str) -> None:
    job_dir = Path(path).resolve().parent
    download_root = Path(DOWNLOAD_DIR).resolve()
    if job_dir.parent == download_root and job_dir.name.startswith("job_"):
        try:
            shutil.rmtree(job_dir)
        except OSError as error:
            print(f"Could not remove temporary download directory {job_dir}: {error}")


def _is_youtube_bot_challenge(error: Exception) -> bool:
    message = str(error).casefold().replace("’", "'")
    return "sign in to confirm" in message and "not a bot" in message


def download_youtube_audio(
    url: str,
    max_duration_seconds: int | None = None,
) -> str:
    """
    Download YouTube audio and convert it to WAV.
    Returns the WAV file path.
    """

    job_dir = tempfile.mkdtemp(prefix="job_", dir=DOWNLOAD_DIR)
    output_template = os.path.join(job_dir, "%(id)s.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
        "ffmpeg_location": FFMPEG_EXE,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "web"]
            }
        },
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],
    }

    if max_duration_seconds is not None:
        def duration_filter(info: dict, incomplete: bool) -> str | None:
            duration = info.get("duration")
            if (
                not incomplete
                and duration is not None
                and duration > max_duration_seconds
            ):
                return (
                    "Video exceeds the maximum duration of "
                    f"{max_duration_seconds // 60} minutes."
                )
            return None

        ydl_opts["match_filter"] = duration_filter

    print(f"\nDownloading:\n{url}\n")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

            downloaded_file = ydl.prepare_filename(info)
            wav_file = os.path.splitext(downloaded_file)[0] + ".wav"

            if not os.path.exists(wav_file):
                raise FileNotFoundError(f"WAV file not found: {wav_file}")

            print("Download completed.")
            return wav_file

    except Exception as e:
        _remove_download_job(os.path.join(job_dir, "download.wav"))
        if _is_youtube_bot_challenge(e):
            raise RuntimeError(
                "YouTube blocked this server from downloading the video. "
                "This app does not accept browser cookies. Try a video that "
                "allows server access, or use run_app.bat with media you are "
                "authorized to use."
            ) from None
        print("\nYT-DLP ERROR:")
        print(e)
        raise


def convert_to_wav(input_path: str) -> str:
    """
    Convert any audio/video file into
    16kHz Mono WAV.
    """

    output_path = os.path.splitext(input_path)[0] + "_converted.wav"

    audio = AudioSegment.from_file(input_path)

    audio = (
        audio
        .set_channels(1)
        .set_frame_rate(16000)
    )

    audio.export(output_path, format="wav")

    return output_path


def chunk_audio(wav_path: str, chunk_minutes: int = 10) -> list[str]:
    """
    Split WAV into 10-minute chunks.
    """

    audio = AudioSegment.from_wav(wav_path)

    chunk_ms = chunk_minutes * 60 * 1000

    chunks = []

    for i, start in enumerate(range(0, len(audio), chunk_ms)):
        chunk = audio[start:start + chunk_ms]

        chunk_path = (
            f"{os.path.splitext(wav_path)[0]}"
            f"_chunk_{i}.wav"
        )

        chunk.export(chunk_path, format="wav")

        chunks.append(chunk_path)

    return chunks


def process_input(
    source: str,
    max_duration_seconds: int | None = None,
) -> list[str]:
    """
    Accepts either:
    - YouTube URL
    - Local audio/video file
    """

    source = source.strip()

    if source.startswith(("http://", "https://")):

        print("\nDetected YouTube URL")

        wav_path = download_youtube_audio(source, max_duration_seconds)

    else:

        print("\nDetected Local File")

        if not os.path.exists(source):
            raise FileNotFoundError(source)

        wav_path = convert_to_wav(source)

    print("\nChunking Audio...\n")

    try:
        chunks = chunk_audio(wav_path)
    except Exception:
        try:
            os.remove(wav_path)
        except FileNotFoundError:
            pass
        _remove_download_job(wav_path)
        raise

    print(f"Done. {len(chunks)} chunk(s) created.")

    return chunks


def cleanup_chunks(chunks: list[str]) -> None:
    """Remove derived WAV chunks and their intermediate base WAV file."""
    base_paths = set()

    for chunk_path in chunks:
        if os.path.exists(chunk_path):
            os.remove(chunk_path)

        chunk_stem = os.path.splitext(chunk_path)[0]
        marker = "_chunk_"
        if marker in chunk_stem:
            base_stem = chunk_stem.rsplit(marker, 1)[0]
            base_paths.add(base_stem + ".wav")

    for base_path in base_paths:
        if os.path.exists(base_path):
            os.remove(base_path)
        _remove_download_job(base_path)