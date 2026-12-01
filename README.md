# AI-ASSISTANT-VIDEO

## Deploy on Vercel

Import this repository into Vercel with the **FastAPI** framework preset. Vercel
uses the `app` object in `app.py` and Python 3.12.

Vercel serves the lightweight browser UI from `public/index.html` and installs
the API-only dependencies declared in `pyproject.toml`. The deployed service
accepts YouTube videos up to 5 minutes; local uploads and longer videos remain
available through the Windows Streamlit app.

Add `SARVAM_API_KEY` in the Vercel project's Environment Variables before
deploying. Keep the key out of Git. For local use, run `run_app.bat`; it installs
the full Streamlit dependencies from `requirements.txt`.

## About

AI Video Assistant is a FastAPI and Streamlit application that transforms YouTube videos, meeting recordings, and pasted transcripts into structured insights using Sarvam AI.

It can retrieve authorized YouTube captions through the official YouTube Data API, accept manually pasted transcripts, summarize conversations, identify decisions and action items, preserve timestamps, extract open questions, and support transcript-grounded Q&A. The project includes a responsive web interface, a local Windows Streamlit interface, and API endpoints for transcript retrieval and analysis.

## Features

• Authorized YouTube caption retrieval using Google OAuth
• Manual transcript paste fallback
• English, Hindi, and Hinglish support
• Structured titles and summaries
• Key discussion points and important insights
• Decisions and action items
• Timestamp extraction
• Questions and answers
• Meeting minutes and recommendations
• Transcript-grounded chat
• Copy, TXT download, and print/PDF options
• Local audio/video transcription with Sarvam speech-to-text
• FastAPI deployment support for Vercel
• Streamlit support for local Windows usage

## Technologies

FastAPI, Pydantic, Streamlit, Sarvam AI, Google YouTube Data API, LangChain, Python, Pydub, FFmpeg, and Vercel.
