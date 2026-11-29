# AI-ASSISTANT-VIDEO

## Deploy on Vercel

Import this repository into Vercel with the **Other** framework preset. Vercel
uses `app:app` as the Python entrypoint and Python 3.12.

Add `SARVAM_API_KEY` in the Vercel project's Environment Variables before
deploying. Keep the key out of Git and do not copy it into this repository.

The app uses CPU-only PyTorch wheels to reduce its machine-learning bundle.
Set `VERCEL_SUPPORT_LARGE_FUNCTIONS=1` in Vercel's project environment
variables so Python functions can exceed the standard 500 MB bundle limit.
Vercel's plan-specific duration and memory limits may still restrict longer
video analyses.
