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
