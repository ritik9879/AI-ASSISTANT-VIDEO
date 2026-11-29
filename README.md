# AI-ASSISTANT-VIDEO

## Deploy on Vercel

Import this repository into Vercel with the **Other** framework preset. Vercel
uses `asgi_app:app` as the Python entrypoint and Python 3.12.

Add `SARVAM_API_KEY` in the Vercel project's Environment Variables before
deploying. Keep the key out of Git and do not copy it into this repository.

The app includes local machine-learning dependencies. If Vercel reports that
the Python function bundle exceeds 500 MB, enable large functions for the
project with `VERCEL_SUPPORT_LARGE_FUNCTIONS=1`. Vercel's function duration and
memory limits may restrict longer video analyses.
