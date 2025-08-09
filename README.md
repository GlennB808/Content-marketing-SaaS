# Affiliate Content Calendar — SaaS MVP

A self-serve web app that generates a **copy-ready affiliate creator plan** (daily posts) for TikTok Shop and other short‑form platforms.

## Features
- Brand form inputs: info, **products**, **briefs**, **offers**
- Multi‑platform outputs: **TikTok**, **IG Reels**, **YouTube Shorts** (platform-specific CTAs and notes)
- **Copy-to-clipboard** + **.txt download**
- Optional **LLM brand-voice polish** (toggle; requires `OPENAI_API_KEY` in `.env`)
- Sample datasets (generic + Scrub Daddy)

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy (Streamlit Community Cloud)
1. Push this folder to a **GitHub repo**.
2. Go to https://streamlit.io/cloud → **New app** → connect repo.
3. Set **main file** to `app.py` → **Deploy**.
4. Share your app URL with brands.

## Optional: LLM brand voice
Create a `.env` file in the project root:
```
OPENAI_API_KEY=sk-...
```

## Optional: Stripe Payments (stub)
- Create a simple landing page (Framer/Webflow) with Stripe checkout.
- Gate the Streamlit app behind a shared secret or token parameter for MVP.
- For full auth/billing, migrate to a backend (FastAPI + Stripe) later.
