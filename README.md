# AI-ASSISTANT-VIDEO

## Deploy on Vercel

Import this repository into Vercel with the **Other** framework preset. Vercel
uses `app:app` as the Python entrypoint and Python 3.12.

Add `SARVAM_API_KEY` in the Vercel project's Environment Variables before
deploying. Keep the key out of Git and do not copy it into this repository.

Speech transcription and chat use Sarvam; add `SARVAM_API_KEY` in Vercel's
Environment Variables. Chroma uses its lightweight ONNX embedding model,
downloaded to the function's writable temporary directory on first use.
Vercel's plan-specific duration and memory limits may restrict longer videos.
