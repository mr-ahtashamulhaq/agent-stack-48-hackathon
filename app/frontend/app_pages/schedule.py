from datetime import date, timedelta

import httpx
import streamlit as st

from app.frontend.backend_client import get_api_url

API_URL = get_api_url()
student_id = st.session_state.get("student_id", "student-1")

st.title("Study schedule", anchor=False)
st.write("Split your ordered topics across the days before your exam and save completion progress.")

with st.container(border=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        student_name = st.text_input("Student name", value="Student", key="sp_student_name").strip()
    with col2:
        exam_date = st.date_input(
            "Exam date",
            value=date.today() + timedelta(days=7),
            min_value=date.today() + timedelta(days=1),
            key="sp_exam_date",
        )
    with col3:
        daily_minutes = st.number_input(
            "Daily study minutes",
            min_value=10,
            max_value=720,
            value=45,
            step=5,
            key="sp_daily_minutes",
        )

    active_cid = int(st.session_state.get("saved_outline_id") or 0)
    curriculum_id = st.number_input(
        "Curriculum ID",
        min_value=0,
        step=1,
        value=active_cid,
        key="sp_curriculum_id",
    )

    btn_build, btn_load = st.columns(2)
    with btn_build:
        if st.button("Build schedule", type="primary", width="stretch", disabled=curriculum_id == 0):
            if not student_id or not student_name:
                st.error("Enter a student ID in the sidebar and a student name.")
            else:
                try:
                    resp = httpx.post(
                        f"{API_URL}/api/v1/study-plan/generate",
                        json={
                            "student_id": student_id,
                            "student_name": student_name,
                            "curriculum_id": int(curriculum_id),
                            "exam_date": exam_date.isoformat(),
                            "daily_minutes": int(daily_minutes),
                        },
                        timeout=30,
                    )
                    if resp.is_error:
                        st.error(resp.json().get("detail", "Could not generate study plan."))
                    else:
                        st.session_state["study_plan_data"] = resp.json()
                        st.session_state["saved_outline_id"] = int(curriculum_id)
                except httpx.RequestError:
                    st.error("Could not reach the BioPath API.")
    with btn_load:
        if st.button("Load saved schedule", width="stretch"):
            try:
                resp = httpx.get(f"{API_URL}/api/v1/study-plan/{student_id}", timeout=30)
                if resp.is_error:
                    st.error(resp.json().get("detail", "No saved plan found for this student."))
                else:
                    loaded = resp.json()
                    st.session_state["study_plan_data"] = loaded
                    st.session_state["saved_outline_id"] = loaded["curriculum_id"]
            except httpx.RequestError:
                st.error("Could not reach the BioPath API.")

study_plan = st.session_state.get("study_plan_data")
if study_plan:
    total_topics = max(1, study_plan["total_topics"])
    st.progress(
        study_plan["completed_count"] / total_topics,
        text=(
            f"{study_plan['student_name']}: {study_plan['completed_count']} of "
            f"{study_plan['total_topics']} topics completed ({study_plan['days_remaining']} days left)"
        ),
    )

    for day in study_plan.get("days", []):
        with st.container(border=True):
            st.markdown(f"**Day {day['day_number']}** ({day['study_date']}) — {day['total_minutes']} min")
            for session in day.get("sessions", []):
                if session.get("is_revision"):
                    st.write(f":orange-badge[:material/replay: Revision] {session['topic_title']} ({session['estimated_minutes']} min)")
                    continue
                is_done = session["status"] == "completed"
                toggled = st.checkbox(
                    f"{session['topic_title']} ({session['estimated_minutes']} min)",
                    value=is_done,
                    key=f"sp-done-{study_plan['plan_id']}-{session['topic_id']}",
                )
                if toggled != is_done:
                    new_status = "completed" if toggled else "pending"
                    try:
                        patch_resp = httpx.patch(
                            f"{API_URL}/api/v1/study-plan/{study_plan['student_id']}/topics/{session['topic_id']}",
                            json={
                                "curriculum_id": study_plan["curriculum_id"],
                                "status": new_status,
                            },
                            timeout=15,
                        )
                        if not patch_resp.is_error:
                            refreshed = httpx.get(
                                f"{API_URL}/api/v1/study-plan/{study_plan['student_id']}",
                                timeout=15,
                            )
                            if not refreshed.is_error:
                                st.session_state["study_plan_data"] = refreshed.json()
                            st.rerun()
                    except httpx.RequestError:
                        st.error("Could not update topic progress.")
