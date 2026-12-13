import uuid

import httpx
import streamlit as st

from app.frontend.backend_client import get_api_url

API_URL = get_api_url()
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

st.title("Chapter & topics", anchor=False)
st.write("Upload a biology chapter outline, edit extracted headings, order prerequisites, and find verified resources.")

upload_col, review_col = st.columns([1, 1.35], gap="large")

with upload_col:
    with st.container(border=True):
        st.subheader("1. Upload outline photo")
        uploaded_image = st.file_uploader(
            "Chapter outline image",
            type=["jpg", "jpeg", "png", "webp"],
            max_upload_size=10,
            help="Supported formats: JPG, PNG, and WEBP up to 10 MB.",
        )
        if uploaded_image is not None:
            image_bytes = uploaded_image.getvalue()
            if len(image_bytes) > MAX_UPLOAD_BYTES:
                st.error("The image must be 10 MB or smaller.")
            else:
                st.image(
                    image_bytes,
                    caption=uploaded_image.name,
                    width="stretch",
                    alt="Uploaded biology textbook chapter outline",
                )
                if st.button("Extract topics", type="primary", width="stretch"):
                    with st.spinner("Reading visible headings from image..."):
                        try:
                            response = httpx.post(
                                f"{API_URL}/api/v1/outline/extract",
                                files={
                                    "file": (
                                        uploaded_image.name,
                                        image_bytes,
                                        uploaded_image.type or "application/octet-stream",
                                    )
                                },
                                timeout=120,
                            )
                            if response.is_error:
                                st.error(response.json().get("detail", "Outline extraction failed."))
                            else:
                                draft = response.json()
                                for topic in draft["topics"]:
                                    topic["_ui_id"] = uuid.uuid4().hex
                                st.session_state["outline_draft"] = draft
                                st.session_state["saved_outline_id"] = None
                        except httpx.RequestError:
                            st.error("Could not reach the BioPath API.")
                        except ValueError:
                            st.error("The BioPath API returned an invalid response.")

with review_col:
    draft = st.session_state.get("outline_draft")
    if not draft:
        with st.container(border=True):
            st.subheader("2. Review & order topics")
            st.info("Upload a chapter photo and click Extract topics to review and order the headings here.")
    else:
        st.subheader("2. Review & edit topics")
        if draft.get("unreadable_text"):
            st.warning("Some text needs your review: " + ", ".join(draft["unreadable_text"]))

        updated_draft = dict(draft)
        updated_draft["chapter_title"] = (
            st.text_input(
                "Chapter title",
                value=draft.get("chapter_title") or "",
                key="outline_chapter_title",
                placeholder="Title not identified",
            )
            or None
        )
        updated_draft["subject"] = (
            st.text_input(
                "Subject",
                value=draft.get("subject") or "",
                key="outline_subject",
            )
            or None
        )

        edited_topics = []
        removed_idx = None
        for index, topic in enumerate(list(draft["topics"])):
            tid = topic.setdefault("_ui_id", uuid.uuid4().hex)
            with st.container(border=True):
                title = st.text_input(
                    f"Topic {index + 1} title",
                    value=topic["title"],
                    key=f"topic-title-{tid}",
                )
                subtopics_text = st.text_area(
                    "Subtopics (one per line)",
                    value="\n".join(topic.get("subtopics", [])),
                    key=f"topic-subtopics-{tid}",
                    height=80,
                )
                row_left, row_right = st.columns([2, 1], vertical_alignment="bottom")
                with row_left:
                    section_number = st.text_input(
                        "Section number",
                        value=topic.get("section_number") or "",
                        key=f"topic-section-{tid}",
                    )
                with row_right:
                    if st.button("Remove", key=f"topic-remove-{tid}", width="stretch"):
                        removed_idx = index
                edited_topics.append(
                    {
                        "title": title.strip(),
                        "subtopics": [line.strip() for line in subtopics_text.splitlines() if line.strip()],
                        "section_number": section_number.strip() or None,
                        "confidence": topic.get("confidence"),
                        "needs_review": topic.get("needs_review", False),
                        "_ui_id": tid,
                    }
                )

        updated_draft["topics"] = edited_topics
        if removed_idx is not None:
            updated_draft["topics"].pop(removed_idx)

        if updated_draft != draft:
            st.session_state["saved_outline_id"] = None
        st.session_state["outline_draft"] = updated_draft
        if removed_idx is not None:
            st.rerun()

        btn_add, btn_save = st.columns(2)
        with btn_add:
            if st.button("Add topic", width="stretch"):
                updated_draft["topics"].append(
                    {
                        "title": "",
                        "subtopics": [],
                        "section_number": None,
                        "confidence": None,
                        "needs_review": True,
                        "_ui_id": uuid.uuid4().hex,
                    }
                )
                st.session_state["outline_draft"] = updated_draft
                st.session_state["saved_outline_id"] = None
                st.rerun()
        with btn_save:
            if st.button("Save outline", type="primary", width="stretch"):
                payload = {
                    key: value
                    for key, value in updated_draft.items()
                    if key in {"chapter_title", "subject", "topics", "unreadable_text", "extraction_notes"}
                }
                payload["topics"] = [
                    {key: value for key, value in topic.items() if key != "_ui_id"}
                    for topic in payload["topics"]
                ]
                try:
                    resp = httpx.post(f"{API_URL}/api/v1/outline/confirm", json=payload, timeout=15)
                    if resp.is_error:
                        st.error(resp.json().get("detail", "The outline could not be saved."))
                    else:
                        result = resp.json()
                        st.session_state["saved_outline_id"] = result["id"]
                        st.success(f"Saved outline #{result['id']}.")
                except httpx.RequestError:
                    st.error("Could not reach the BioPath API.")

st.divider()
st.subheader("3. Order curriculum & find resources")

default_cid = int(st.session_state.get("saved_outline_id") or 0)
curriculum_id = st.number_input(
    "Saved outline ID",
    min_value=0,
    step=1,
    value=default_cid,
    help="Use the saved outline ID from step 2.",
)

act1, act2, act3 = st.columns(3)
with act1:
    if st.button("Order topics", disabled=curriculum_id == 0, width="stretch"):
        with st.spinner("Building prerequisite learning order..."):
            try:
                resp = httpx.post(f"{API_URL}/api/v1/outline/curriculum/{int(curriculum_id)}", timeout=180)
                if resp.is_error:
                    st.error(resp.json().get("detail", "Could not generate curriculum."))
                else:
                    st.session_state["saved_outline_id"] = int(curriculum_id)
                    st.session_state["ordered_topics_preview"] = resp.json().get("ordered_topics", [])
                    st.success("Topics ordered by prerequisites.")
            except httpx.RequestError:
                st.error("Could not reach the BioPath API.")

with act2:
    if st.button("Find resources", type="primary", disabled=curriculum_id == 0, width="stretch"):
        with st.spinner("Searching and checking learning links..."):
            try:
                resp = httpx.post(f"{API_URL}/api/v1/resources/research/{int(curriculum_id)}", timeout=300)
                if resp.is_error:
                    st.error(resp.json().get("detail", "Resource research failed."))
                else:
                    st.session_state["resource_results"] = resp.json()
                    st.session_state["resource_results_id"] = int(curriculum_id)
            except httpx.RequestError:
                st.error("Could not reach the BioPath API.")

with act3:
    if st.button("Load saved links", disabled=curriculum_id == 0, width="stretch"):
        try:
            resp = httpx.get(f"{API_URL}/api/v1/resources/curriculum/{int(curriculum_id)}", timeout=30)
            if resp.is_error:
                st.error(resp.json().get("detail", "Could not load saved resources."))
            else:
                st.session_state["resource_results"] = resp.json()
                st.session_state["resource_results_id"] = int(curriculum_id)
        except httpx.RequestError:
            st.error("Could not reach the BioPath API.")

ordered_preview = st.session_state.get("ordered_topics_preview")
if ordered_preview:
    with st.container(border=True):
        st.write("Recommended study order:")
        for idx, topic_name in enumerate(ordered_preview, start=1):
            st.write(f"{idx}. {topic_name}")

resource_results = st.session_state.get("resource_results")
if resource_results and st.session_state.get("resource_results_id") == int(curriculum_id):
    for topic_result in resource_results.get("topics", []):
        with st.expander(f"{topic_result['topic_title']} ({topic_result['research_status']})", expanded=False):
            if topic_result.get("error"):
                st.warning(topic_result["error"])
            if not topic_result.get("resources"):
                st.info("No verified resources met the relevance threshold for this topic.")
            for res in topic_result.get("resources", []):
                with st.container(border=True):
                    st.markdown(f"**{res['title']}** :green-badge[:material/verified: Verified]")
                    st.write(res.get("description") or "No search preview available.")
                    st.caption(
                        f"Domain: {res['domain']} | Difficulty: {res['difficulty']} | "
                        f"Relevance estimate: {res['relevance_score']}/100"
                    )
                    if res.get("evaluation_explanation"):
                        st.write("Why selected: " + res["evaluation_explanation"])
                    st.link_button("Open resource", res.get("final_url") or res["url"], width="content")
