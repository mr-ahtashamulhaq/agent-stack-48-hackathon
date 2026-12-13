import sys
from pathlib import Path

import httpx
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.frontend.backend_client import ensure_backend_running, get_api_url

st.set_page_config(page_title="BioPath", page_icon=":material/biotech:", layout="wide")

backend_ok = ensure_backend_running()
API_URL = get_api_url()

with st.sidebar:
    st.title("BioPath", anchor=False)
    st.caption("Molecular biology study workspace")
    if backend_ok:
        st.caption(":green-badge[:material/check_circle: Backend ready]")
    else:
        st.caption(":orange-badge[:material/warning: Backend offline]")

    st.session_state.setdefault("student_id", "student-1")
    student_id = st.text_input("Student ID", key="student_id")
    if st.button("Load saved progress", width="stretch"):
        if student_id.strip():
            try:
                resp = httpx.get(f"{API_URL}/api/v1/study-plan/{student_id.strip()}", timeout=10)
                if resp.status_code == 200:
                    loaded = resp.json()
                    st.session_state["study_plan_data"] = loaded
                    st.session_state["saved_outline_id"] = loaded["curriculum_id"]
                    st.rerun()
                else:
                    st.warning("No saved plan found for this student ID.")
            except httpx.RequestError:
                st.error("Could not reach the BioPath API.")

pages = [
    st.Page("app_pages/overview.py", title="Study overview", icon=":material/dashboard:"),
    st.Page("app_pages/chapter.py", title="Chapter & topics", icon=":material/biotech:"),
    st.Page("app_pages/schedule.py", title="Study schedule", icon=":material/calendar_month:"),
    st.Page("app_pages/tutor.py", title="Tutor & quiz", icon=":material/school:"),
]

nav = st.navigation(pages)
nav.run()
