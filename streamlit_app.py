"""Streamlit UI entrypoint for the AI Video Assistant."""

import streamlit as st
import html
import os
import tempfile
from dotenv import load_dotenv
from utils.audio_processor import process_input, cleanup_chunks
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

# ─── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Video Assistant",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Nunito:wght@400;600;700;800&display=swap');

/*
  Design concept: "Basecamp Journal"
  A sunrise-over-the-summit scene: layered mountain silhouettes, a glowing
  sun, an ocean horizon and a rolling wave divider. Warm paper-toned cards
  read like postcards / field-notebook pages pinned to a trail map. The
  pipeline becomes a hiking trail with numbered checkpoints — order really
  does carry meaning here (step 1 before step 2), so the numbering earns
  its place instead of decorating.

  Tokens
  sky   #8ec9e0 → #f3d9a8 (dawn gradient)   ocean  #0e4f5c / #1b7a8c
  peaks  far #93a9b8 · mid #5d7787 · near #37505d
  paper (surface) #fbf6ea · paper-2 #f1e8d4 · line #ddceac
  ink #2b3a40 · ink-muted #6c7d82
  accent (sunrise coral) #e8794f · accent-2 (forest) #4c8c6b
  type: Fraunces (display serif) · Nunito (body/UI)
*/

:root {
    --sky-top: #7fb8d8;
    --sky-horizon: #ffd9a3;
    --ocean: #0e4f5c;
    --ocean-light: #1b7a8c;
    --peak-far: #93a9b8;
    --peak-mid: #5d7787;
    --peak-near: #37505d;

    --paper: #fbf6ea;
    --paper-2: #f1e8d4;
    --line: #ddceac;
    --ink: #2b3a40;
    --ink-muted: #6c7d82;

    --coral: #e8794f;
    --forest: #4c8c6b;
    --gold: #e0a83c;
    --danger: #c1503b;
}

/* ── Global Reset ── */
html, body, [class*="css"] {
    font-family: 'Nunito', sans-serif;
    background-color: var(--paper) !important;
    color: var(--ink) !important;
}

.stApp {
    background: var(--paper) !important;
}

/* ── Sidebar: trail map with topographic contours ── */
[data-testid="stSidebar"] {
    background: var(--paper-2) !important;
    border-right: 1px solid var(--line) !important;
    background-image:
        repeating-radial-gradient(circle at 30% 15%, transparent 0 26px, rgba(55,80,93,0.05) 26px 27px),
        repeating-radial-gradient(circle at 90% 80%, transparent 0 34px, rgba(76,140,107,0.05) 34px 35px) !important;
}
[data-testid="stSidebar"] * { color: var(--ink) !important; }

/* ── Headings ── */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Fraunces', serif !important;
    color: var(--ink) !important;
}

/* ── Hero: sunrise over the range ── */
.hero-scene {
    position: relative;
    height: 220px;
    border-radius: 16px;
    overflow: hidden;
    margin-bottom: 0;
    background: linear-gradient(180deg, var(--sky-top) 0%, #cfe6ec 35%, var(--sky-horizon) 78%, #ffcf94 100%);
}

.hero-sun {
    position: absolute;
    top: 34px; left: 12%;
    width: 68px; height: 68px;
    border-radius: 50%;
    background: radial-gradient(circle, #fff6df 0%, #ffe6a8 45%, rgba(255,214,140,0) 72%);
    box-shadow: 0 0 40px 10px rgba(255,214,140,0.55);
}

.peak {
    position: absolute;
    bottom: 0;
    width: 100%;
    height: 140px;
}
.peak-far  { clip-path: polygon(0% 100%, 8% 45%, 22% 70%, 34% 30%, 48% 62%, 60% 20%, 74% 58%, 88% 35%, 100% 100%); background: var(--peak-far); opacity: 0.75; height: 120px; }
.peak-mid  { clip-path: polygon(0% 100%, 14% 60%, 30% 88%, 42% 40%, 58% 78%, 72% 32%, 86% 70%, 100% 100%); background: var(--peak-mid); opacity: 0.9; height: 95px; }
.peak-near { clip-path: polygon(0% 100%, 10% 72%, 26% 100%, 40% 55%, 55% 95%, 68% 48%, 82% 88%, 100% 60%, 100% 100%); background: var(--peak-near); height: 68px; }

.hero-text-wrap {
    position: absolute;
    left: 2rem; top: 1.6rem;
    z-index: 5;
}

.hero-title {
    font-family: 'Fraunces', serif;
    font-size: clamp(1.9rem, 4vw, 2.9rem);
    font-weight: 700;
    line-height: 1.05;
    margin: 0;
    color: #ffffff;
    text-shadow: 0 2px 14px rgba(20,40,50,0.35);
}

.hero-sub {
    font-family: 'Nunito', sans-serif;
    font-size: 0.85rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #fff4e2;
    text-shadow: 0 1px 8px rgba(20,40,50,0.3);
    margin-top: 0.4rem;
}

/* ── Wave divider ── */
.wave-divider {
    height: 42px;
    width: 100%;
    margin-bottom: 1.5rem;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 120' preserveAspectRatio='none'%3E%3Cpath d='M0,45 C180,100 340,0 600,45 C860,90 1020,10 1200,50 L1200,120 L0,120 Z' fill='%231b7a8c'/%3E%3C/svg%3E");
    background-size: 100% 100%;
    background-repeat: no-repeat;
    border-radius: 0 0 16px 16px;
}

.wave-divider.thin { height: 20px; opacity: 0.85; }

/* ── Postcard content cards ── */
.card {
    background: var(--paper);
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 1.4rem 1.5rem;
    margin-bottom: 1rem;
    position: relative;
    box-shadow: 0 3px 12px rgba(43,58,64,0.06);
    transition: box-shadow 0.2s, transform 0.15s;
}
.card:hover { box-shadow: 0 6px 20px rgba(43,58,64,0.12); transform: translateY(-1px); }

.card-title {
    font-family: 'Fraunces', serif;
    font-size: 0.95rem;
    font-weight: 600;
    letter-spacing: 0.01em;
    color: var(--ink);
    margin-bottom: 0.7rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    border-bottom: 1px dashed var(--line);
    padding-bottom: 0.5rem;
}

.card-content {
    font-size: 0.92rem;
    line-height: 1.75;
    color: var(--ink);
}

/* ── Badges as trail flags ── */
.badge {
    display: inline-block;
    padding: 0.22rem 0.65rem;
    border-radius: 20px;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}
.badge-purple { background: rgba(27,122,140,0.12); color: var(--ocean-light); border: 1px solid rgba(27,122,140,0.3); }
.badge-cyan   { background: rgba(76,140,107,0.12); color: var(--forest);      border: 1px solid rgba(76,140,107,0.3); }
.badge-green  { background: rgba(232,121,79,0.12); color: var(--coral);       border: 1px solid rgba(232,121,79,0.3); }

/* ── Inputs & Buttons ── */
.stTextInput > div > div > input,
.stSelectbox > div > div {
    background: #ffffff !important;
    border: 1px solid var(--line) !important;
    border-radius: 8px !important;
    color: var(--ink) !important;
    font-family: 'Nunito', sans-serif !important;
}
.stTextInput > div > div > input:focus {
    border-color: var(--ocean-light) !important;
    box-shadow: 0 0 0 2px rgba(27,122,140,0.18) !important;
}

.stButton > button {
    background: linear-gradient(135deg, var(--coral), #d9622f) !important;
    color: #fffaf1 !important;
    border: none !important;
    border-radius: 24px !important;
    font-family: 'Fraunces', serif !important;
    font-weight: 600 !important;
    font-size: 0.92rem !important;
    letter-spacing: 0.02em !important;
    padding: 0.6rem 1.6rem !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 22px rgba(232,121,79,0.4) !important;
}
.stButton > button[kind="secondary"] {
    background: #ffffff !important;
    color: var(--ink) !important;
    border: 1px solid var(--line) !important;
}

/* ── Trail checkpoints (pipeline status) ── */
.trail {
    position: relative;
    padding-left: 6px;
}
.checkpoint {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    padding: 0.5rem 0.2rem;
    position: relative;
    font-size: 0.82rem;
}
.checkpoint:not(:last-child)::before {
    content: '';
    position: absolute;
    left: 13px; top: 28px;
    width: 2px; height: 24px;
    background-image: linear-gradient(var(--line), var(--line) 60%, transparent 60%);
    background-size: 2px 8px;
}
.cp-marker {
    width: 27px; height: 27px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.7rem; font-weight: 700;
    flex-shrink: 0;
    border: 2px solid var(--line);
    background: var(--paper);
    color: var(--ink-muted);
}
.cp-active  { border-color: var(--coral); color: var(--coral); box-shadow: 0 0 0 4px rgba(232,121,79,0.15); }
.cp-done    { border-color: var(--forest); background: var(--forest); color: #fff; }
.cp-label   { font-weight: 700; color: var(--ink); }
.cp-sub     { display: block; font-size: 0.66rem; color: var(--ink-muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; }

/* ── Chat — postcards from the trail ── */
.chat-container {
    background: var(--paper-2);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 1.25rem;
    max-height: 420px;
    overflow-y: auto;
    margin-bottom: 1rem;
}
.chat-msg { margin-bottom: 1rem; display: flex; flex-direction: column; gap: 0.25rem; }
.chat-label {
    font-family: 'Fraunces', serif;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.04em;
}
.chat-bubble {
    display: inline-block;
    padding: 0.65rem 1.05rem;
    border-radius: 14px;
    font-size: 0.87rem;
    line-height: 1.6;
    max-width: 90%;
}
.user-label  { color: var(--coral); }
.bot-label   { color: var(--ocean-light); }
.user-bubble { background: #fff; border: 1px solid rgba(232,121,79,0.3); align-self: flex-end; box-shadow: 0 2px 8px rgba(43,58,64,0.06); }
.bot-bubble  { background: #eaf4f2; border: 1px solid rgba(27,122,140,0.25); align-self: flex-start; box-shadow: 0 2px 8px rgba(43,58,64,0.06); }

/* ── Divider ── */
hr { border: none !important; border-top: 1px dashed var(--line) !important; margin: 1.5rem 0 !important; }

/* ── Transcript box — field notes ── */
.transcript-box {
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 1.25rem;
    font-size: 0.85rem;
    line-height: 1.85;
    max-height: 300px;
    overflow-y: auto;
    color: var(--ink-muted);
    white-space: pre-wrap;
    word-break: break-word;
    background-image: repeating-linear-gradient(180deg, transparent 0, transparent 27px, var(--line) 28px);
}

/* ── Stale Streamlit elements ── */
.stProgress > div > div > div { background: var(--coral) !important; }
.stSpinner > div { border-top-color: var(--coral) !important; }
[data-testid="stMarkdownContainer"] p { color: var(--ink) !important; }
label { color: var(--ink-muted) !important; font-size: 0.8rem !important; font-weight: 600 !important; }

/* scrollbar */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--paper-2); }
::-webkit-scrollbar-thumb { background: var(--line); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--ocean-light); }
</style>
""", unsafe_allow_html=True)

# ─── Session State Init ──────────────────────────────────────────────────────────
for key, default in {
    "result": None,
    "chat_history": [],
    "processing": False,
    "pipeline_done": False,
    "pipeline_steps": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─── Helpers ────────────────────────────────────────────────────────────────────
def step_status(steps: dict, key: str) -> str:
    s = steps.get(key, "pending")
    if s == "active":  return "active"
    if s == "done":    return "done"
    return "pending"

def render_step_bar(label: str, key: str, icon: str, num: int):
    state = step_status(st.session_state.pipeline_steps, key)
    marker_cls = {"active": "cp-marker cp-active", "done": "cp-marker cp-done", "pending": "cp-marker"}[state]
    marker_txt = "✓" if state == "done" else str(num)
    status_word = {"active": "On the trail…", "done": "Reached", "pending": "Ahead"}[state]
    st.markdown(f"""
    <div class="checkpoint">
        <div class="{marker_cls}">{marker_txt}</div>
        <div>
            <span class="cp-label">{icon} {label}</span>
            <span class="cp-sub">{status_word}</span>
        </div>
    </div>""", unsafe_allow_html=True)

# ─── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="hero-title" style="font-size:1.5rem;color:var(--ink);text-shadow:none">🏔️ AI Video</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub" style="color:var(--ink-muted);text-shadow:none">Meeting Basecamp</div>', unsafe_allow_html=True)
    st.markdown("---")

    st.markdown('<span class="badge badge-purple">Trailhead</span>', unsafe_allow_html=True)
    with st.form("source_form"):
        source = st.text_input(
            "YouTube URL or server file path",
            placeholder="https://youtube.com/watch?v=...",
            help="For files on your computer, use the upload control below.",
        )
        uploaded_file = st.file_uploader(
            "Or upload audio/video",
            type=["mp3", "wav", "m4a", "aac", "ogg", "flac", "mp4", "mov", "mkv", "webm"],
        )
        language = st.selectbox("Language", ["english", "hinglish"], index=0)
        run_btn = st.form_submit_button("🧭  Analyze meeting", width="stretch")

    if st.session_state.pipeline_done:
        st.markdown("---")
        st.markdown('<span class="badge badge-cyan">The Trail</span>', unsafe_allow_html=True)
        st.markdown('<div class="trail">', unsafe_allow_html=True)
        for idx, (step, icon, label) in enumerate([
            ("audio",      "🔊", "Audio Processing"),
            ("transcript", "📝", "Transcription"),
            ("title",      "🏷️", "Title Generation"),
            ("summary",    "📋", "Summarisation"),
            ("extract",    "🔍", "Extraction"),
            ("rag",        "🧠", "RAG Engine"),
        ], start=1):
            render_step_bar(label, step, icon, idx)
        st.markdown('</div>', unsafe_allow_html=True)

# ─── Main Area ──────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-scene">
    <div class="hero-sun"></div>
    <div class="peak peak-far"></div>
    <div class="peak peak-mid"></div>
    <div class="peak peak-near"></div>
    <div class="hero-text-wrap">
        <div class="hero-title">AI Video Assistant</div>
        <div class="hero-sub">Transcribe · Summarise · Chat with your Meetings</div>
    </div>
</div>
<div class="wave-divider"></div>
""", unsafe_allow_html=True)

# ── Run Pipeline ────────────────────────────────────────────────────────────────
if run_btn:
    if bool(source.strip()) == bool(uploaded_file):
        st.error("Enter a YouTube URL or upload one media file, not both.")
    else:
        st.session_state.pipeline_done = False
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_steps = {}
        chunks = []
        uploaded_path = None

        def update_step(key, state, status):
            st.session_state.pipeline_steps[key] = state
            label = key.replace("_", " ").title()
            status.write(f"{'Working' if state == 'active' else 'Finished'}: {label}")

        try:
            if uploaded_file:
                suffix = os.path.splitext(uploaded_file.name)[1].lower()
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                    temp_file.write(uploaded_file.getbuffer())
                    uploaded_path = temp_file.name
                input_source = uploaded_path
            else:
                input_source = source.strip()

            with st.status("Analyzing your meeting…", expanded=True) as pipeline_status:
                update_step("audio", "active", pipeline_status)
                chunks = process_input(input_source)
                update_step("audio", "done", pipeline_status)

                update_step("transcript", "active", pipeline_status)
                transcript = transcribe_all(chunks, language)
                update_step("transcript", "done", pipeline_status)

                update_step("title", "active", pipeline_status)
                title = generate_title(transcript)
                update_step("title", "done", pipeline_status)

                update_step("summary", "active", pipeline_status)
                summary = summarize(transcript)
                update_step("summary", "done", pipeline_status)

                update_step("extract", "active", pipeline_status)
                action_items = extract_action_items(transcript)
                decisions = extract_key_decisions(transcript)
                questions = extract_questions(transcript)
                update_step("extract", "done", pipeline_status)

                update_step("rag", "active", pipeline_status)
                rag_chain = build_rag_chain(transcript)
                update_step("rag", "done", pipeline_status)
                pipeline_status.update(label="Analysis complete", state="complete")

                st.session_state.result = {
                    "title": title,
                    "transcript": transcript,
                    "summary": summary,
                    "action_items": action_items,
                    "key_decisions": decisions,
                    "open_questions": questions,
                    "rag_chain": rag_chain,
                }
                st.session_state.pipeline_done = True
            st.rerun()
        except Exception as e:
            for k in ["audio","transcript","title","summary","extract","rag"]:
                if st.session_state.pipeline_steps.get(k) == "active":
                    st.session_state.pipeline_steps[k] = "pending"
            st.error(f"Analysis failed: {e}")
        finally:
            cleanup_chunks(chunks)
            if uploaded_path and os.path.exists(uploaded_path):
                os.remove(uploaded_path)

# ── Results ──────────────────────────────────────────────────────────────────────
if st.session_state.result:
    r = st.session_state.result
    title = html.escape(str(r["title"]))
    summary = html.escape(str(r["summary"])).replace("\n", "<br>")
    action_items = html.escape(str(r["action_items"])).replace("\n", "<br>")
    decisions = html.escape(str(r["key_decisions"])).replace("\n", "<br>")
    questions = html.escape(str(r["open_questions"])).replace("\n", "<br>")
    transcript = html.escape(str(r["transcript"])).replace("\n", "<br>")

    # Title banner
    st.markdown(f"""
    <div class="card">
        <div class="card-title">📌 Session Title</div>
        <div style="font-family:'Fraunces',serif;font-size:1.5rem;font-weight:700;color:var(--ink)">
            {title}
        </div>
    </div>""", unsafe_allow_html=True)

    # Top row: summary + transcript
    col1, col2 = st.columns([3, 2], gap="medium")

    with col1:
        st.markdown(f"""
        <div class="card">
            <div class="card-title">📋 Summary</div>
            <div class="card-content">{summary}</div>
        </div>""", unsafe_allow_html=True)

    with col2:
        with st.expander("📝 Full Transcript", expanded=False):
            st.markdown(f'<div class="transcript-box">{transcript}</div>', unsafe_allow_html=True)

    # Second row: action items | decisions | questions
    c1, c2, c3 = st.columns(3, gap="medium")

    with c1:
        st.markdown(f"""
        <div class="card">
            <div class="card-title">✅ Action Items</div>
            <div class="card-content">{action_items}</div>
        </div>""", unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="card">
            <div class="card-title">🔑 Key Decisions</div>
            <div class="card-content">{decisions}</div>
        </div>""", unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="card">
            <div class="card-title">❓ Open Questions</div>
            <div class="card-content">{questions}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="wave-divider thin"></div>', unsafe_allow_html=True)

    # ── RAG Chat ──────────────────────────────────────────────────────────────
    st.markdown('<div style="font-family:\'Fraunces\',serif;font-size:1.3rem;font-weight:700;margin-bottom:1rem;color:var(--ink)">💬 Chat with your Meeting</div>', unsafe_allow_html=True)

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if st.button("Clear chat", type="secondary"):
        st.session_state.chat_history = []
        st.rerun()

    if question := st.chat_input("Ask a question about this meeting"):
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Thinking…"):
                    answer = ask_question(r["rag_chain"], question)
                st.markdown(answer)
                st.session_state.chat_history.append(
                    {"role": "assistant", "content": answer}
                )
            except Exception as e:
                st.error(f"Could not answer that question: {e}")

else:
    # Empty state
    st.markdown("""
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:4rem 2rem;text-align:center">
        <div style="font-size:3.5rem;margin-bottom:1rem">⛺</div>
        <div style="font-family:'Fraunces',serif;font-size:1.6rem;font-weight:700;color:var(--ink);margin-bottom:0.5rem">
            Ready When You Are
        </div>
        <div style="color:var(--ink-muted);font-size:0.9rem;max-width:400px;line-height:1.7">
            Paste a YouTube URL or upload a media file, choose your language, and start the analysis.
        </div>
        <div style="margin-top:2rem;display:flex;gap:0.7rem;flex-wrap:wrap;justify-content:center">
            <span class="badge badge-purple">Transcription</span>
            <span class="badge badge-cyan">Summarisation</span>
            <span class="badge badge-green">RAG Chat</span>
        </div>
    </div>""", unsafe_allow_html=True)