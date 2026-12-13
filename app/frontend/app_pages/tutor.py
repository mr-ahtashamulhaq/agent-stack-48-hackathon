import httpx
import streamlit as st

from app.frontend.backend_client import get_api_url

API_URL = get_api_url()
student_id = st.session_state.get("student_id", "student-1")
study_plan = st.session_state.get("study_plan_data")

st.title("Tutor & quiz", anchor=False)
st.write("Read a clear explanation with an everyday analogy, take a 3-question check, and review weak concepts.")

learn_topics: dict[str, str] = {}
if study_plan:
    for day in study_plan.get("days", []):
        for session in day.get("sessions", []):
            if not session.get("is_revision"):
                learn_topics[session["topic_title"]] = session["topic_id"]

learn_curriculum_id = (
    study_plan["curriculum_id"] if study_plan else st.session_state.get("saved_outline_id")
)

if not learn_topics or not learn_curriculum_id:
    st.info("Build or load a study schedule first so you can pick a topic here.")
else:
    topic_titles = list(learn_topics.keys())
    preferred = st.session_state.get("preferred_topic_title")
    default_index = topic_titles.index(preferred) if preferred in topic_titles else 0

    selected_title = st.selectbox(
        "Choose a topic",
        options=topic_titles,
        index=default_index,
        key="learn_topic_select",
    )
    selected_topic_id = learn_topics[selected_title]

    if st.button("Start lesson and quiz", type="primary", width="content"):
        with st.spinner("Preparing explanation and 3-question check..."):
            try:
                start_resp = httpx.post(
                    f"{API_URL}/api/v1/learn/start",
                    json={
                        "student_id": student_id,
                        "curriculum_id": learn_curriculum_id,
                        "topic_id": selected_topic_id,
                    },
                    timeout=90,
                )
                if start_resp.is_error:
                    st.error(start_resp.json().get("detail", "Could not start learning session."))
                else:
                    st.session_state["learn_session"] = start_resp.json()
                    st.session_state["learn_curriculum_id"] = learn_curriculum_id
                    st.session_state["learn_result"] = None
            except httpx.RequestError:
                st.error("Could not reach the BioPath API.")

learn_session = st.session_state.get("learn_session")
if learn_session:
    teaching = learn_session["teaching"]
    with st.container(border=True):
        st.subheader(f"{learn_session['topic_title']} (Attempt {learn_session['attempt_number']})")
        st.write(teaching["simple_explanation"])
        st.info(teaching["analogy"], title="Everyday analogy")
        if teaching.get("key_terms"):
            st.write("Key terms:")
            st.pills(
                "Key terms",
                options=teaching["key_terms"],
                selection_mode="single",
                label_visibility="collapsed",
                key=f"terms_{learn_session['attempt_id']}",
            )

    with st.form(f"quiz_form_{learn_session['attempt_id']}"):
        st.subheader("3-question check")
        user_answers: list[str] = []
        for idx, q in enumerate(learn_session["questions"]):
            choice = st.radio(
                f"Q{idx + 1}. {q['question']}",
                options=q["options"],
                key=f"quiz_{learn_session['attempt_id']}_q_{idx}",
            )
            user_answers.append(choice)
        submitted = st.form_submit_button("Check my answers", type="primary", width="content")

    if submitted:
        try:
            sub_resp = httpx.post(
                f"{API_URL}/api/v1/learn/submit",
                json={
                    "student_id": student_id,
                    "attempt_id": learn_session["attempt_id"],
                    "answers": user_answers,
                },
                timeout=60,
            )
            if sub_resp.is_error:
                st.error(sub_resp.json().get("detail", "Could not grade quiz."))
            else:
                result = sub_resp.json()
                st.session_state["learn_result"] = result
                if result["passed"]:
                    refreshed = httpx.get(f"{API_URL}/api/v1/study-plan/{student_id}", timeout=15)
                    if not refreshed.is_error:
                        st.session_state["study_plan_data"] = refreshed.json()
        except httpx.RequestError:
            st.error("Could not reach the BioPath API.")

learn_result = st.session_state.get("learn_result")
if learn_result:
    if learn_result["passed"]:
        st.success(learn_result["feedback"], title=f"Passed with {learn_result['mastery_level']}% mastery")
    elif learn_result["next_action"] == "schedule_revision":
        st.warning(
            learn_result["feedback"] + " You reached 3 attempts, so this topic is flagged for revision.",
            title="Revision scheduled",
        )
    else:
        st.warning(learn_result["feedback"], title="Review weak concepts")
        if learn_result.get("weak_concepts"):
            st.write("Concepts to review: " + ", ".join(learn_result["weak_concepts"]))
        if learn_result.get("reteaching"):
            rt = learn_result["reteaching"]
            with st.container(border=True):
                st.subheader("New explanation")
                st.write(rt["simple_explanation"])
                st.info(rt["analogy"], title="New analogy")
        if learn_result.get("suggested_resource"):
            res = learn_result["suggested_resource"]
            st.link_button(f"Review: {res['title']}", res["url"], width="content")
        if st.button("Try a new quiz", width="content", key=f"retry_{learn_result['attempt_id']}"):
            with st.spinner("Generating fresh questions..."):
                try:
                    cid_for_retry = st.session_state.get("learn_curriculum_id") or learn_curriculum_id
                    retry_resp = httpx.post(
                        f"{API_URL}/api/v1/learn/start",
                        json={
                            "student_id": student_id,
                            "curriculum_id": cid_for_retry,
                            "topic_id": learn_session["topic_id"],
                        },
                        timeout=90,
                    )
                    if not retry_resp.is_error:
                        st.session_state["learn_session"] = retry_resp.json()
                        st.session_state["learn_result"] = None
                        st.rerun()
                except httpx.RequestError:
                    st.error("Could not reach the BioPath API.")
