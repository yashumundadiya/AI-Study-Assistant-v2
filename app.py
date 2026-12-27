import json
import os
import re
from io import BytesIO

import streamlit as st
from pypdf import PdfReader
from google import genai

st.set_page_config(page_title="AI Study Assistant", page_icon="📚", layout="wide")

# ---------- Helpers ----------

def get_api_key():
    try:
        return st.secrets.get("GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    except Exception:
        return os.getenv("GEMINI_API_KEY", "")


def extract_pdf_text(uploaded_file):
    reader = PdfReader(uploaded_file)
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(f"[Page {page_number}]\n{page_text}")
    return "\n\n".join(pages)


def get_model_name():
    # Override this in Streamlit Secrets or environment variables if needed.
    try:
        return st.secrets.get("GEMINI_MODEL", os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    except Exception:
        return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def ask_gemini(prompt, document_text, api_key, language="English"):
    client = genai.Client(api_key=api_key)
    context = document_text[:80000]
    language_instruction = (
        "Answer in Hindi. Use simple, natural Hindi and keep technical terms in English where useful."
        if language == "Hindi"
        else "Answer in clear, beginner-friendly English."
    )
    response = client.models.generate_content(
        model=get_model_name(),
        contents=f"""You are a careful, friendly study tutor.
Use the student's uploaded study material as the main source.
If the answer is not in the material, say so clearly before adding general knowledge.
{language_instruction}

STUDY MATERIAL:
{context}

STUDENT REQUEST:
{prompt}
"""
    )
    return response.text or "The AI returned an empty response. Please try again."


def generate_quiz(document_text, api_key, number, level, language):
    client = genai.Client(api_key=api_key)
    context = document_text[:80000]
    language_instruction = "Write questions, options and explanations in Hindi." if language == "Hindi" else "Write questions, options and explanations in English."
    prompt = f"""Create exactly {number} {level.lower()} multiple-choice questions based only on the study material.
{language_instruction}
Return ONLY valid JSON, with this exact structure:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}},
      "answer": "A",
      "explanation": "Short explanation"
    }}
  ]
}}
The answer value must be exactly one letter: A, B, C, or D.
Do not include markdown fences or text outside JSON.

STUDY MATERIAL:
{context}
"""
    response = client.models.generate_content(model=get_model_name(), contents=prompt)
    raw = response.text or ""
    # Be tolerant if the model wraps JSON in markdown fences.
    match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not match:
        raise ValueError("The AI did not return quiz data in the expected format. Please generate the quiz again.")
    data = json.loads(match.group(0))
    questions = data.get("questions", [])
    if len(questions) != number:
        raise ValueError(f"The AI returned {len(questions)} questions instead of {number}. Please try again.")
    for q in questions:
        if not isinstance(q.get("options"), dict) or q.get("answer") not in ["A", "B", "C", "D"]:
            raise ValueError("The quiz format was incomplete. Please generate it again.")
    return questions


def init_state():
    defaults = {
        "document_text": "",
        "document_name": "",
        "chat_history": [],
        "summary_text": "",
        "quiz_questions": [],
        "quiz_submitted": False,
        "quiz_score": None,
        "quiz_signature": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ---------- UI ----------

init_state()
st.title("📚 AI Study Assistant")
st.caption("Your personal study companion — ask questions, create revision notes and practise with quizzes.")

with st.sidebar:
    st.header("⚙️ Settings")
    language = st.selectbox("Response language", ["English", "Hindi"])
    st.caption("AI responses, summaries and quizzes will use this language.")
    st.divider()
    st.subheader("🔐 API configuration")
    st.caption("Add GEMINI_API_KEY in Streamlit app Settings → Secrets. Never put your key in GitHub.")
    st.caption(f"Model: {get_model_name()}")
    st.divider()
    st.subheader("📌 Privacy")
    st.caption("Extracted PDF text is sent to Google Gemini when you use an AI feature. Chat and quiz state is kept for this browser session only.")

api_key = get_api_key()
uploaded_file = st.file_uploader("Upload your notes (PDF)", type=["pdf"], help="Text-based PDFs are supported. Scanned PDFs need OCR.")

if uploaded_file is not None:
    try:
        # Re-extract only when a different file is uploaded.
        if st.session_state.document_name != uploaded_file.name:
            extracted = extract_pdf_text(uploaded_file)
            if not extracted.strip():
                st.error("No selectable text was found. This may be a scanned PDF; OCR is not included yet.")
            else:
                st.session_state.document_text = extracted
                st.session_state.document_name = uploaded_file.name
                st.session_state.chat_history = []
                st.session_state.summary_text = ""
                st.session_state.quiz_questions = []
                st.session_state.quiz_submitted = False
                st.session_state.quiz_score = None
                st.success(f"Loaded {uploaded_file.name} — {len(extracted):,} characters extracted.")
    except Exception as error:
        st.error(f"Could not read this PDF: {error}")

if st.session_state.document_text:
    st.subheader(f"📄 Current document: {st.session_state.document_name}")
    with st.expander("Preview extracted text"):
        st.text(st.session_state.document_text[:5000])

    if not api_key:
        st.warning("AI features are not enabled. Add GEMINI_API_KEY in Streamlit app Settings → Secrets.")
    else:
        tab_chat, tab_summary, tab_quiz = st.tabs(["💬 Ask questions", "📝 Study notes", "🧠 Practice quiz"])

        with tab_chat:
            st.subheader("Ask your study material")
            for item in st.session_state.chat_history:
                with st.chat_message(item["role"]):
                    st.markdown(item["content"])

            question = st.chat_input("Ask a question about your PDF...")
            col1, col2 = st.columns([1, 5])
            with col1:
                if st.button("Clear chat"):
                    st.session_state.chat_history = []
                    st.rerun()

            if question:
                st.session_state.chat_history.append({"role": "user", "content": question})
                with st.chat_message("user"):
                    st.markdown(question)
                with st.chat_message("assistant"):
                    with st.spinner("Reading your notes..."):
                        try:
                            answer = ask_gemini(question, st.session_state.document_text, api_key, language)
                            st.markdown(answer)
                            st.session_state.chat_history.append({"role": "assistant", "content": answer})
                        except Exception as error:
                            st.error(f"AI request failed: {error}")

        with tab_summary:
            st.subheader("Create revision notes")
            summary_style = st.selectbox(
                "Summary style",
                ["Exam-ready notes", "Simple explanation", "Short revision points", "Detailed chapter summary"],
            )
            if st.button("Create study notes", type="primary"):
                prompt = (
                    f"Create {summary_style.lower()} from the study material. "
                    "Use clear headings, definitions, important points and examples where relevant. "
                    "Do not invent facts that are not supported by the material."
                )
                with st.spinner("Preparing your notes..."):
                    try:
                        st.session_state.summary_text = ask_gemini(
                            prompt, st.session_state.document_text, api_key, language
                        )
                    except Exception as error:
                        st.error(f"AI request failed: {error}")

            if st.session_state.summary_text:
                st.markdown(st.session_state.summary_text)
                safe_name = Path(st.session_state.document_name).stem.replace(" ", "_")
                st.download_button(
                    "⬇️ Download study notes",
                    data=st.session_state.summary_text,
                    file_name=f"{safe_name}_study_notes.md",
                    mime="text/markdown",
                )

        with tab_quiz:
            st.subheader("Test what you have learned")
            col_a, col_b = st.columns(2)
            with col_a:
                number = st.selectbox("Number of questions", [5, 10, 15, 20])
            with col_b:
                level = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
            signature = (number, level, language, st.session_state.document_name)

            if st.button("Generate new quiz", type="primary"):
                with st.spinner("Creating your quiz..."):
                    try:
                        questions = generate_quiz(
                            st.session_state.document_text, api_key, number, level, language
                        )
                        st.session_state.quiz_questions = questions
                        st.session_state.quiz_submitted = False
                        st.session_state.quiz_score = None
                        st.session_state.quiz_signature = signature
                        for i in range(len(questions)):
                            st.session_state.pop(f"quiz_answer_{i}", None)
                    except Exception as error:
                        st.error(f"Quiz generation failed: {error}")

            if st.session_state.quiz_questions:
                st.caption(f"{len(st.session_state.quiz_questions)} questions · {level} difficulty")
                for i, q in enumerate(st.session_state.quiz_questions):
                    st.markdown(f"**Q{i + 1}. {q['question']}**")
                    options = q["options"]
                    st.radio(
                        "Choose one answer",
                        options=["A", "B", "C", "D"],
                        format_func=lambda key, opts=options: f"{key}. {opts.get(key, '')}",
                        key=f"quiz_answer_{i}",
                        disabled=st.session_state.quiz_submitted,
                        label_visibility="collapsed",
                    )
                    st.divider()

                if not st.session_state.quiz_submitted:
                    if st.button("Submit answers", type="primary"):
                        score = 0
                        for i, q in enumerate(st.session_state.quiz_questions):
                            if st.session_state.get(f"quiz_answer_{i}") == q["answer"]:
                                score += 1
                        st.session_state.quiz_score = score
                        st.session_state.quiz_submitted = True
                        st.rerun()
                else:
                    score = st.session_state.quiz_score or 0
                    total = len(st.session_state.quiz_questions)
                    st.success(f"Your score: {score}/{total} ({score / total * 100:.0f}%)")
                    for i, q in enumerate(st.session_state.quiz_questions):
                        selected = st.session_state.get(f"quiz_answer_{i}")
                        correct = q["answer"]
                        if selected == correct:
                            st.markdown(f"✅ **Q{i + 1}: Correct**")
                        else:
                            st.markdown(f"❌ **Q{i + 1}: Incorrect** — Correct answer: **{correct}**")
                        st.caption(q.get("explanation", ""))
                    st.download_button(
                        "⬇️ Download quiz result",
                        data=f"Quiz score: {score}/{total}\n",
                        file_name="quiz_result.txt",
                        mime="text/plain",
                    )
else:
    st.info("👆 Upload a PDF to get started.")
    st.markdown("""
    **What you can do**
    - Ask questions about your notes with chat history
    - Generate and download revision notes
    - Take interactive MCQ quizzes and see your score
    - Get responses in English or Hindi
    """)
