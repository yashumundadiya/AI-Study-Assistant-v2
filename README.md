# AI Study Assistant v2 📚

A Streamlit + Google Gemini study app that can read text-based PDFs, answer questions, create downloadable revision notes, and run interactive MCQ quizzes.

## Features
- PDF upload and text extraction
- Ask questions with session chat history
- English or Hindi responses
- Exam-ready, simple, short, or detailed study notes
- Download generated notes as Markdown
- Interactive MCQ quiz with score and explanations
- Download a simple quiz score report

## Requirements
- Python 3.10+
- A Google Gemini API key

## Run locally
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

On macOS/Linux, activate with `source .venv/bin/activate`.

## Configure secrets
Create `.streamlit/secrets.toml`:
```toml
GEMINI_API_KEY = "your_actual_key"
# Optional:
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

Never commit `secrets.toml` or a real API key to GitHub. For Streamlit Community Cloud, open your app's Settings → Secrets and add the same TOML values there.

## Deploy on Streamlit Community Cloud
- Repository: `yashumundadiya/AI-Study-Assistant`
- Branch: `main`
- Main file path: `app.py`
- Ensure `requirements.txt` is in the repository root.
- Add `GEMINI_API_KEY` under the deployed app's Settings → Secrets.

## Privacy and limitations
- Extracted PDF text is sent to Google Gemini when an AI feature is used.
- Only the first 80,000 characters are included in the AI prompt.
- Scanned/image-only PDFs are not supported because OCR is not included.
- Chat history and quiz state are stored in Streamlit session state; they are not durable user accounts or cross-device history.
- Do not use this starter app to collect sensitive personal information.
- Gemini model availability and quotas can change. If the configured model is unavailable for your API key, set `GEMINI_MODEL` in Secrets to a currently supported model from Google AI Studio.

## Planned next steps
- Persistent accounts and saved progress using a managed database and secure authentication
- Voice input using a speech-to-text service
- OCR for scanned PDFs
- Better retrieval for long documents
