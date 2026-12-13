import os
import threading
import time

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def _sync_streamlit_secrets() -> None:
    """Copy Streamlit Cloud secrets into os.environ so FastAPI settings can read them."""
    try:
        for key, value in st.secrets.items():
            if isinstance(value, str) and key not in os.environ:
                os.environ[key] = value
    except Exception:
        pass


def get_api_url() -> str:
    _sync_streamlit_secrets()
    return os.getenv("BIOPATH_API_URL", "http://127.0.0.1:8000").rstrip("/")


@st.cache_resource
def ensure_backend_running() -> bool:
    """Start FastAPI in a background thread if no external backend is already listening."""
    api_url = get_api_url()
    try:
        resp = httpx.get(f"{api_url}/health", timeout=2)
        if resp.status_code == 200:
            return True
    except httpx.RequestError:
        pass

    if not api_url.startswith(("http://127.0.0.1", "http://localhost")):
        return False

    def _run_server() -> None:
        import uvicorn
        from app.main import app

        uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")

    thread = threading.Thread(target=_run_server, daemon=True)
    thread.start()

    for _ in range(30):
        try:
            resp = httpx.get(f"{api_url}/health", timeout=1)
            if resp.status_code == 200:
                return True
        except httpx.RequestError:
            time.sleep(0.3)
    return False
