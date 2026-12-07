# PDF study assistant

Generate study guides and practice quizzes from PDFs with Streamlit and Gemini.

## Run locally

Install the dependencies and provide a Gemini API key using an environment
variable, a local `.env` file, or `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "your-gemini-api-key"
```

Then start the app:

```bash
streamlit run app.py
```

Local `.env` and `.streamlit/secrets.toml` files are ignored by Git. Do not commit
API keys.

## Deploy on Streamlit Community Cloud

Create an app from this repository's `main` branch and set `app.py` as the entry
point. In the app's settings, add the Gemini key under **Secrets**:

```toml
GEMINI_API_KEY = "your-gemini-api-key"
```

GitHub Actions runs the test suite on pushes and pull requests targeting `main`.
Streamlit Community Cloud automatically redeploys the app when changes are
pushed to its connected branch.
