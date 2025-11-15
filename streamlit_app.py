from pathlib import Path
import time
import streamlit as st
import inngest
from dotenv import load_dotenv
import os
import requests

# video generation imports
from data_processor import PDFProcessor
from processors.video_script_generator import VideoScriptGenerator
from models.llm_model import LLMModel
from models.tts_model import TTSModel
from video.video_generator import VideoGenerator

load_dotenv()

st.set_page_config(page_title="ESRL Project", page_icon="📄", layout="centered")

# ------------------- Inngest Helpers -------------------

@st.cache_resource
def get_inngest_client() -> inngest.Inngest:
    return inngest.Inngest(app_id="esrl_app", is_production=False)


def save_uploaded_pdf(file) -> Path:
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)
    file_path = uploads_dir / file.name
    file_bytes = file.getbuffer()
    file_path.write_bytes(file_bytes)
    return file_path


def send_esrl_ingest_event_sync(pdf_path: Path):
    client = get_inngest_client()
    return client.send_sync(
        inngest.Event(
            name="esrl/ingest_pdf",
            data={
                "pdf_path": str(pdf_path.resolve()),
                "source_id": pdf_path.name,
            },
        )
    )


def send_esrl_query_event_sync(question: str, top_k: int):
    client = get_inngest_client()
    return client.send_sync(
        inngest.Event(
            name="esrl/query_pdf",
            data={
                "question": question,
                "top_k": top_k,
            },
        )
    )


def _inngest_api_base() -> str:
    return os.getenv("INNGEST_API_BASE", "http://127.0.0.1:8288/v1")


def fetch_runs(event_id: str) -> list[dict]:
    url = f"{_inngest_api_base()}/events/{event_id}/runs"
    resp = requests.get(url)
    resp.raise_for_status()
    data = resp.json()
    return data.get("data", [])


def wait_for_run_output(event_id: str, timeout_s: float = 120.0, poll_interval_s: float = 0.5) -> dict:
    start = time.time()
    last_status = None

    while True:
        runs = fetch_runs(event_id)

        if runs:
            run = runs[0]
            status = run.get("status")
            last_status = status or last_status

            if status in ("Completed", "Succeeded", "Success", "Finished"):
                return run.get("output") or {}

            if status in ("Failed", "Cancelled"):
                raise RuntimeError(f"Function run {status}")

        if time.time() - start > timeout_s:
            raise TimeoutError(f"Timed out waiting for run output (last status: {last_status})")

        time.sleep(poll_interval_s)


# ------------------- UI -------------------

st.title("Upload your notes to get answers & video explanations")
uploaded = st.file_uploader("Choose a PDF", type=["pdf"], accept_multiple_files=False)

pdf_saved_path = None
if uploaded is not None:
    with st.spinner("Uploading and triggering ingestion..."):
        pdf_saved_path = save_uploaded_pdf(uploaded)
        event_id = send_esrl_ingest_event_sync(pdf_saved_path)

        # DO NOT BLOCK — wait only for query, NOT ingestion
        st.success("Ingestion event sent! Processing in background.")
        st.caption("You can now generate video or ask questions.")

# ------------------- VIDEO GENERATION -------------------

if pdf_saved_path is not None:

    st.subheader("🎥 Generate Video Explanation of Your Notes")

    if st.button("Generate Video"):

        with st.spinner("Generating video explanation..."):

            # Extract PDF text
            processor = PDFProcessor()
            pdf_text = processor.extract_full_text(str(pdf_saved_path))

            # Generate script
            llm = LLMModel()
            script_gen = VideoScriptGenerator(llm)
            script = script_gen.create_script(pdf_text)

            # Convert script → audio
            tts = TTSModel()
            audio_path = tts.generate_audio(script, "outputs/audio/explanation.wav")

            # Convert audio → video
            video_gen = VideoGenerator()
            video_file = video_gen.generate_video(script, audio_path)

        st.success("Video generated successfully!")
        st.video(video_file)


st.divider()
st.header("Ask a question about your notes")

# ------------------- Q&A SECTION -------------------

with st.form("esrl_query_form"):
    question = st.text_input("Your question:")
    top_k = st.number_input("How many chunks to retrieve:", min_value=1, max_value=20, value=5)
    submitted = st.form_submit_button("Ask")

    if submitted and question.strip():
        with st.spinner("Processing your question..."):

            event_id = send_esrl_query_event_sync(question.strip(), int(top_k))
            output = wait_for_run_output(event_id)

            answer = output.get("answer", "")
            sources = output.get("sources", [])

        st.subheader("Answer")
        st.write(answer or "(No answer found)")

        if sources:
            st.caption("Sources")
            for s in sources:
                st.write(f"- {s}")
