import os
from typing import Optional

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from streamlit.errors import StreamlitSecretNotFoundError


MODEL_NAME = "gemini-3.5-flash-lite"
STUDY_GUIDE = "Study Guide Summary"
PRACTICE_QUIZ = "Practice Quiz"

PROMPTS = {
    STUDY_GUIDE: (
        "Create a clear, well-organized study guide from this PDF. Use Markdown with "
        "descriptive headings, concise explanations of key concepts, important terms "
        "and definitions, and a short recap of the most important takeaways. Base the "
        "guide only on the document and preserve important context."
    ),
    PRACTICE_QUIZ: (
        "Create a practice quiz based only on this PDF. Use Markdown and include a "
        "variety of question types, such as multiple choice, short answer, and "
        "true/false. Finish with a clearly separated answer key that explains the "
        "answers using information from the document."
    ),
}


def generate_notes(pdf_file, mode: str, api_key: str) -> str:
    """Upload a PDF, generate Markdown notes, and always remove the remote file."""
    client = genai.Client(api_key=api_key)
    remote_file: Optional[types.File] = None

    try:
        remote_file = client.files.upload(
            file=pdf_file,
            config=types.UploadFileConfig(
                mime_type="application/pdf",
                display_name=pdf_file.name,
            ),
        )
        if not remote_file.name or not remote_file.uri or not remote_file.mime_type:
            raise RuntimeError(
                "Gemini returned incomplete metadata for the uploaded PDF. "
                "Please try again."
            )

        interaction = client.interactions.create(
            model=MODEL_NAME,
            input=[
                {
                    "type": "document",
                    "uri": remote_file.uri,
                    "mime_type": remote_file.mime_type,
                },
                {"type": "text", "text": PROMPTS[mode]},
            ],
            store=False,
            stream=False,
        )
        output_text = getattr(interaction, "output_text", None)
        if not isinstance(output_text, str) or not output_text:
            raise RuntimeError("Gemini returned an empty response. Please try again.")
        return output_text
    finally:
        try:
            if remote_file is not None and remote_file.name:
                client.files.delete(name=remote_file.name)
        finally:
            client.close()


def get_api_key() -> Optional[str]:
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except (KeyError, StreamlitSecretNotFoundError):
        api_key = None

    return api_key or os.getenv("GEMINI_API_KEY") or None


def main() -> None:
    load_dotenv()

    st.set_page_config(
        page_title="PDF Study Assistant",
        page_icon="📚",
        layout="centered",
    )
    st.title("📚 PDF Study Assistant")
    st.write(
        "Turn your course materials into a focused study guide or a practice quiz."
    )

    api_key = get_api_key()
    if not api_key:
        st.error(
            "GEMINI_API_KEY is not set. Add it to Streamlit secrets, your environment "
            "or a local `.env` file, then restart the app."
        )
        st.stop()

    pdf_file = st.file_uploader("Upload a PDF", type=["pdf"])
    mode = st.radio(
        "What would you like to create?",
        options=[STUDY_GUIDE, PRACTICE_QUIZ],
        horizontal=True,
    )

    if pdf_file is not None:
        st.caption(f"Selected: {pdf_file.name} ({pdf_file.size:,} bytes)")

    if st.button("Generate", type="primary", disabled=pdf_file is None):
        try:
            with st.spinner("Reading your PDF and generating Markdown..."):
                notes = generate_notes(pdf_file, mode, api_key)
            st.success("Your notes are ready.")
            st.markdown(notes)
            st.download_button(
                label="Download Markdown",
                data=notes,
                file_name=(
                    "study-guide.md"
                    if mode == STUDY_GUIDE
                    else "practice-quiz.md"
                ),
                mime="text/markdown",
            )
        except Exception as error:
            st.error(f"Could not generate notes: {error}")


if __name__ == "__main__":
    main()
