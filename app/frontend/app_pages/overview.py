import httpx
import streamlit as st

from app.frontend.backend_client import get_api_url

API_URL = get_api_url()
student_id = st.session_state.get("student_id", "student-1")
study_plan = st.session_state.get("study_plan_data")

st.title("Study overview", anchor=False)
st.write("Track your exam timeline, topic mastery, and next study step.")

if not study_plan and student_id:
    try:
        resp = httpx.get(f"{API_URL}/api/v1/study-plan/{student_id}", timeout=5)
        if resp.status_code == 200:
            study_plan = resp.json()
            st.session_state["study_plan_data"] = study_plan
            st.session_state["saved_outline_id"] = study_plan["curriculum_id"]
    except httpx.RequestError:
        pass

if not study_plan:
    with st.container(border=True):
        st.subheader("No active study plan yet")
        st.write(
            "Upload a textbook chapter outline on Chapter & topics, confirm the topics, "
            "and build a schedule to start tracking your progress."
        )
        if st.button("Go to Chapter & topics", type="primary", width="content"):
            st.switch_page("app_pages/chapter.py")
else:
    history = None
    try:
        hist_resp = httpx.get(
            f"{API_URL}/api/v1/learn/history/{student_id}/{study_plan['curriculum_id']}",
            timeout=5,
        )
        if hist_resp.status_code == 200:
            history = hist_resp.json()
    except httpx.RequestError:
        pass

    mastery_items = history.get("mastery", []) if history else []
    revision_count = sum(1 for item in mastery_items if item.get("needs_revision"))

    with st.grid(3, gap="medium"):
        st.metric(
            "Days to exam",
            f"{study_plan['days_remaining']}",
            border=True,
            height="stretch",
        )
        st.metric(
            "Topics mastered",
            f"{study_plan['completed_count']} / {study_plan['total_topics']}",
            border=True,
            height="stretch",
        )
        st.metric(
            "Revision needed",
            f"{revision_count}",
            border=True,
            height="stretch",
        )

    total_topics = max(1, study_plan["total_topics"])
    st.progress(
        study_plan["completed_count"] / total_topics,
        text=f"Overall chapter completion: {study_plan['completed_count']} of {study_plan['total_topics']} topics",
    )

    next_session = None
    for day in study_plan.get("days", []):
        for session in day.get("sessions", []):
            if not session.get("is_revision") and session.get("status") != "completed":
                next_session = (day, session)
                break
        if next_session:
            break

    with st.container(border=True):
        st.subheader("Next study focus")
        if next_session:
            day_info, topic_info = next_session
            st.write(f"Topic: {topic_info['topic_title']}")
            st.caption(
                f"Scheduled for Day {day_info['day_number']} ({day_info['study_date']}) "
                f"for {topic_info['estimated_minutes']} minutes."
            )
            if st.button("Open in Tutor & quiz", type="primary", width="content"):
                st.session_state["preferred_topic_title"] = topic_info["topic_title"]
                st.switch_page("app_pages/tutor.py")
        else:
            st.success("All scheduled topics are complete. Review weak areas or take a final practice check.")

    if mastery_items:
        with st.container(border=True):
            st.subheader("Topic mastery scores")
            chart_rows = [
                {"Topic": item["topic_title"], "Mastery": item["mastery_level"]}
                for item in mastery_items
            ]
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis"},
                    "dataset": {"source": chart_rows},
                    "xAxis": {"type": "category"},
                    "yAxis": {"type": "value", "min": 0, "max": 100},
                    "series": [{"type": "bar", "name": "Mastery %"}],
                },
                height=260,
                alt="Bar chart showing student mastery percentage for each studied topic",
            )
