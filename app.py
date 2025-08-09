
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from dateutil.parser import parse as parse_date
from pathlib import Path
import json, os
from dotenv import load_dotenv

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

st.set_page_config(page_title="Affiliate Content Calendar", page_icon="📅", layout="wide")
st.title("📅 Affiliate Content Calendar — Copy/Paste Generator")
st.caption("Create a ready-to-paste daily plan for affiliate creators. Multi-platform.")

# Sidebar: global settings
with st.sidebar:
    st.header("Settings")
    platform_options = ["TikTok","IG Reels","YouTube Shorts"]
    platforms = st.multiselect("Platforms", platform_options, default=["TikTok"])
    start_date = st.date_input("Start date", value=datetime.today())
    days = st.number_input("Number of days", min_value=3, max_value=60, value=14, step=1)
    posts_per_day = st.number_input("Posts per day", min_value=1, max_value=5, value=2)
    use_llm = st.toggle("Use LLM brand-voice polish", value=False, help="Requires OPENAI_API_KEY in .env")
    # Config import/export
    st.markdown("---")
    st.write("Config")
    uploaded_json = st.file_uploader("Load saved config (.json)", type=["json"])
    if uploaded_json is not None:
        try:
            cfg = json.load(uploaded_json)
            st.session_state["cfg"] = cfg
            st.success("Config loaded. Review below.")
        except Exception as e:
            st.error(f"Invalid JSON: {e}")
    if st.button("Export current config"):
        cfg_out = st.session_state.get("cfg", {})
        st.download_button("Download config.json", data=json.dumps(cfg_out, indent=2), file_name="affiliate_config.json")

# LLM helper
def llm_polish(text, voice="professional, concise"):
    if not use_llm or not OPENAI_API_KEY:
        return text
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role":"system","content": f"Rewrite the following in a {voice} brand voice. Keep emojis, bullets, dates. Make it concise and clear."},
                {"role":"user","content": text},
            ],
            temperature=0.3
        )
        return resp.choices[0].message.content
    except Exception as e:
        return text + f"\n\n[LLM error: {e}]"

# Brand form
st.subheader("1) Brand Info")
cfg = st.session_state.get("cfg", {})
col1, col2 = st.columns(2)
with col1:
    brand_name = st.text_input("Brand name", value=cfg.get("brand_name","Your Brand"))
    brand_voice = st.text_input("Brand voice (adjectives)", value=cfg.get("brand_voice","friendly, trustworthy, high-energy"))
    hashtags = st.text_input("Default hashtags", value=cfg.get("hashtags","#tiktokshop #ad #yourbrand"))
with col2:
    compliance = st.text_area("Compliance/guardrails", value=cfg.get("compliance","Disclose #ad; follow brand claims guidance; no unsafe tips."))
    kpis = st.text_input("KPI targets", value=cfg.get("kpis","CTR≥1.5%, CVR≥2.5%, ROAS≥2.0"))
personas_csv = st.text_input("Personas (comma separated)", value=cfg.get("personas","Persona A, Persona B, Persona C"))
sounds_csv = st.text_input("Sound themes (comma separated)", value=cfg.get("sounds","Trending sound, Calm/lofi, ASMR cleaning"))

st.subheader("2) Products")
st.caption("Upload products.csv with columns: ProductName, HeroClaim, KeyBenefits, CTA, LandingURL, PayoutPct, Priority (High/Med/Low)")
prod_file = st.file_uploader("Upload products.csv", type=["csv"])
if "products_df" not in st.session_state:
    st.session_state["products_df"] = pd.DataFrame([
        {"ProductName":"Hero Product","HeroClaim":"Best-in-class result","KeyBenefits":"benefit1; benefit2","CTA":"Shop now","LandingURL":"https://example.com","PayoutPct":"15%","Priority":"High"}
    ])
if prod_file is not None:
    try:
        st.session_state["products_df"] = pd.read_csv(prod_file).fillna("")
        st.success("Products loaded")
    except Exception as e:
        st.error(f"Product CSV error: {e}")
st.dataframe(st.session_state["products_df"], use_container_width=True)

st.subheader("3) Content Briefs")
st.caption("Upload briefs.csv with: BriefName, Hook, Beats, CTAOptions")
briefs_upload = st.file_uploader("Upload briefs.csv", type=["csv"])
if "briefs_df" not in st.session_state:
    st.session_state["briefs_df"] = pd.DataFrame([
        {"BriefName":"Product Demo","Hook":"Watch how fast this works","Beats":"Hook → Demo → Proof → CTA","CTAOptions":"Shop now | Try it today"},
        {"BriefName":"UGC Testimonial","Hook":"I didn’t believe it… until I tried it","Beats":"Hook → Real reaction → Cutaways → CTA","CTAOptions":"Grab yours | Save this for later"},
        {"BriefName":"Offer Drop","Hook":"Weekend-only bundle deal","Beats":"Hook → Offer → Value → Scarcity → CTA","CTAOptions":"Grab it before it’s gone"}
    ])
if briefs_upload is not None:
    try:
        st.session_state["briefs_df"] = pd.read_csv(briefs_upload).fillna("")
        st.success("Briefs loaded")
    except Exception as e:
        st.error(f"Brief CSV error: {e}")
st.dataframe(st.session_state["briefs_df"], use_container_width=True)

st.subheader("4) Key Dates / Offers (optional)")
st.caption("Upload key_dates.csv with: Date (YYYY-MM-DD), Occasion, Offer, CouponCode")
offers_upload = st.file_uploader("Upload key_dates.csv", type=["csv"])
if "offers_df" not in st.session_state:
    st.session_state["offers_df"] = pd.DataFrame([])
if offers_upload is not None:
    try:
        st.session_state["offers_df"] = pd.read_csv(offers_upload).fillna("")
        st.success("Key dates loaded")
    except Exception as e:
        st.error(f"Key dates CSV error: {e}")
offers_df = st.session_state["offers_df"]

# Load platform presets
presets = json.loads(Path("platform_presets.json").read_text())

# Generators
def rotate(lst, i):
    return lst[i % len(lst)] if lst else ""

def pick_product(df, idx):
    if df.empty:
        return {}
    pr_map = {"high":3,"med":2,"low":1}
    df2 = df.copy()
    df2["score"] = df2["Priority"].astype(str).str.lower().map(pr_map).fillna(1)
    df2 = df2.sort_values("score", ascending=False).reset_index(drop=True)
    return df2.iloc[idx % len(df2)].to_dict()

def build_text_plan():
    personas = [p.strip() for p in personas_csv.split(",") if p.strip()]
    sounds = [s.strip() for s in sounds_csv.split(",") if s.strip()]
    briefs = st.session_state["briefs_df"].to_dict("records")
    prods = st.session_state["products_df"]
    pillar_list = ["Demo/Challenge", "UGC/Social Proof", "Education", "Offer/Promo", "Live Commerce"]

    # offers
    offer_map = {}
    if offers_df is not None and not offers_df.empty:
        tmp = offers_df.copy()
        tmp["Date"] = pd.to_datetime(tmp["Date"]).dt.date.astype(str)
        offer_map = tmp.set_index("Date")[["Occasion","Offer","CouponCode"]].to_dict("index")

    lines = []
    dt = datetime.combine(start_date, datetime.min.time())
    header = [
        f"**{brand_name} Affiliate Creator Plan**",
        f"Dates: {dt.strftime('%b %d, %Y')} — {(dt + timedelta(days=int(days)-1)).strftime('%b %d, %Y')}",
        f"Voice: {brand_voice}",
        f"Platforms: {', '.join(platforms)}",
        f"KPIs: {kpis}",
        ""
    ]
    lines.extend(header)

    for d_i in range(int(days)):
        day = dt + timedelta(days=d_i)
        for p in range(int(posts_per_day)):
            prod = pick_product(prods, d_i + p)
            brief = briefs[(d_i + p) % len(briefs)] if briefs else {"BriefName":"Product Demo","Hook":"What makes this different","Beats":"Hook → Demo → Proof → CTA","CTAOptions":"Shop now"}
            persona = rotate(personas, d_i + p)
            sound = rotate(sounds, d_i + p)
            pillar = rotate(pillar_list, d_i + p)

            lines.append(f"**{day.strftime('%a, %b %d')}**")
            lines.append(f"- 🎯 **Pillar:** {pillar}")
            lines.append(f"- 📹 **Brief:** {brief.get('BriefName','')} — “{brief.get('Hook','')}”")
            lines.append(f"- 🧪 **Beats:** {brief.get('Beats','')}")
            lines.append(f"- 🧩 **Persona:** {persona}")
            lines.append(f"- 🧷 **Product:** {prod.get('ProductName','')} – *{prod.get('HeroClaim','')}*")
            lines.append(f"- 🔗 **Link:** {prod.get('LandingURL','')}")
            lines.append(f"- 🏷 **Hashtags:** {hashtags}")

            # Offers
            od = day.date().isoformat()
            if od in offer_map:
                lines.append(f"- 💰 **Offer:** {offer_map[od]['Offer']}")
                code = offer_map[od].get("CouponCode","")
                if str(code).strip():
                    lines.append(f"- 🔑 **Code:** `{code}`")

            # Platform section
            for plat in platforms:
                preset = presets.get(plat, {})
                ctas = preset.get("cta_variants", ["Shop now"])
                note = preset.get("notes","")
                lines.append(f"  - 🧭 **{plat}:** {ctas[(d_i+p) % len(ctas)]} • {note}")

            lines.append(f"- 🎵 **Sound:** {sound}")
            lines.append(f"- 💡 **Creator Notes:** Disclose #ad; {compliance}")
            lines.append("")

    block = "\n".join(lines)
    block = llm_polish(block, brand_voice)
    return block

st.subheader("5) Generate Output")
if st.button("Generate copy-ready plan"):
    text_block = build_text_plan()
    st.session_state["output_text"] = text_block

if "output_text" in st.session_state:
    st.subheader("Copy/Paste Output")
    st.code(st.session_state["output_text"])
    st.download_button("Download .txt", data=st.session_state["output_text"], file_name=f"{brand_name.lower().replace(' ','_')}_affiliate_plan.txt")
    st.markdown("""
        <script>
        function copyText() {
          const codeblocks = parent.document.querySelectorAll('pre');
          if (codeblocks.length) {
            const text = codeblocks[codeblocks.length-1].innerText;
            navigator.clipboard.writeText(text);
            alert('Copied to clipboard!');
          }
        }
        </script>
        <button onclick="copyText()">Copy to Clipboard</button>
    """, unsafe_allow_html=True)
