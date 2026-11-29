# AI-ASSISTANT-VIDEO

## Deploy on Vercel

Import this repository into Vercel with the **FastAPI** framework preset. Vercel
uses the `app` object in `app.py` and Python 3.12.

Add `SARVAM_API_KEY` in the Vercel project's Environment Variables before
deploying. Keep the key out of Git and do not copy it into this repository.

Speech transcription and chat use Sarvam; add `SARVAM_API_KEY` in Vercel's
Environment Variables. Meeting Q&A uses a lightweight in-memory keyword index
to keep the Python function within Vercel's bundle limits.
Vercel's plan-specific duration and memory limits may restrict longer videos.
