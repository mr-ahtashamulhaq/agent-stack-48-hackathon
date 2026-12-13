from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import (
    SavedChapterOutline,
    StudentProfile,
    StudyPlanRecord,
    TopicProgressRecord,
)
from app.schemas.study_plan import (
    GenerateStudyPlanRequest,
    StudyDayPlan,
    StudyPlanResponse,
    TopicProgressResponse,
    TopicProgressUpdateRequest,
)
from app.services.resource_ids import topic_resource_id
from app.services.study_planner import build_study_schedule

router = APIRouter(prefix="/api/v1/study-plan", tags=["study plan"])


def _build_response(
    plan: StudyPlanRecord,
    student_name: str,
    ordered_topics: list[str],
    progress_by_topic: dict[str, str],
) -> StudyPlanResponse:
    days: list[StudyDayPlan] = []
    for raw_day in plan.plan_days:
        sessions = []
        for item in raw_day.get("sessions", []):
            status = progress_by_topic.get(item["topic_id"], item.get("status", "pending"))
            sessions.append({**item, "status": status})
        days.append(StudyDayPlan(**{**raw_day, "sessions": sessions}))

    completed_count = sum(
        1
        for title in ordered_topics
        if progress_by_topic.get(topic_resource_id(plan.curriculum_id, title)) == "completed"
    )
    days_remaining = max(0, (plan.exam_date - date.today()).days)
    return StudyPlanResponse(
        plan_id=plan.id,
        student_id=plan.student_id,
        student_name=student_name,
        curriculum_id=plan.curriculum_id,
        exam_date=plan.exam_date,
        daily_minutes=plan.daily_minutes,
        days_remaining=days_remaining,
        completed_count=completed_count,
        total_topics=len(ordered_topics),
        days=days,
    )


@router.post("/generate", response_model=StudyPlanResponse, status_code=201)
def generate_study_plan(
    payload: GenerateStudyPlanRequest,
    db: Annotated[Session, Depends(get_db)],
) -> StudyPlanResponse:
    outline_record = db.scalar(
        select(SavedChapterOutline).where(
            SavedChapterOutline.id == payload.curriculum_id,
            SavedChapterOutline.confirmed.is_(True),
        )
    )
    if outline_record is None:
        raise HTTPException(status_code=404, detail="Confirmed outline not found.")

    ordered_topics = list((outline_record.outline_data or {}).get("ordered_topics") or [])
    if not ordered_topics:
        raise HTTPException(
            status_code=409,
            detail="Generate the curriculum order before creating a study plan.",
        )

    student = db.get(StudentProfile, payload.student_id)
    if student is None:
        student = StudentProfile(
            id=payload.student_id,
            name=payload.student_name,
            exam_date=payload.exam_date,
            daily_minutes=payload.daily_minutes,
        )
        db.add(student)
    else:
        student.name = payload.student_name
        student.exam_date = payload.exam_date
        student.daily_minutes = payload.daily_minutes

    existing_progress = {
        row.topic_id: row
        for row in db.scalars(
            select(TopicProgressRecord).where(
                TopicProgressRecord.student_id == payload.student_id,
                TopicProgressRecord.curriculum_id == payload.curriculum_id,
            )
        )
    }
    completed_ids = {
        tid for tid, row in existing_progress.items() if row.status == "completed"
    }

    try:
        _, plan_days = build_study_schedule(
            curriculum_id=payload.curriculum_id,
            ordered_topics=ordered_topics,
            exam_date=payload.exam_date,
            daily_minutes=payload.daily_minutes,
            completed_topic_ids=completed_ids,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    for title in ordered_topics:
        tid = topic_resource_id(payload.curriculum_id, title)
        if tid not in existing_progress:
            db.add(
                TopicProgressRecord(
                    student_id=payload.student_id,
                    curriculum_id=payload.curriculum_id,
                    topic_id=tid,
                    topic_title=title,
                    status="pending",
                )
            )

    plan = StudyPlanRecord(
        student_id=payload.student_id,
        curriculum_id=payload.curriculum_id,
        exam_date=payload.exam_date,
        daily_minutes=payload.daily_minutes,
        plan_days=plan_days,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    progress_map = {tid: row.status for tid, row in existing_progress.items()}
    return _build_response(plan, student.name, ordered_topics, progress_map)


@router.get("/{student_id}", response_model=StudyPlanResponse)
def get_saved_study_plan(
    student_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> StudyPlanResponse:
    student = db.get(StudentProfile, student_id)
    plan = db.scalar(
        select(StudyPlanRecord)
        .where(StudyPlanRecord.student_id == student_id)
        .order_by(StudyPlanRecord.created_at.desc(), StudyPlanRecord.id.desc())
    )
    if student is None or plan is None:
        raise HTTPException(status_code=404, detail="Saved study plan not found.")

    outline_record = db.get(SavedChapterOutline, plan.curriculum_id)
    ordered_topics = (
        list((outline_record.outline_data or {}).get("ordered_topics") or [])
        if outline_record is not None
        else []
    )
    progress_map = {
        row.topic_id: row.status
        for row in db.scalars(
            select(TopicProgressRecord).where(
                TopicProgressRecord.student_id == student_id,
                TopicProgressRecord.curriculum_id == plan.curriculum_id,
            )
        )
    }
    return _build_response(plan, student.name, ordered_topics, progress_map)


@router.patch("/{student_id}/topics/{topic_id}", response_model=TopicProgressResponse)
def update_topic_progress(
    student_id: str,
    topic_id: str,
    payload: TopicProgressUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
) -> TopicProgressResponse:
    record = db.scalar(
        select(TopicProgressRecord).where(
            TopicProgressRecord.student_id == student_id,
            TopicProgressRecord.curriculum_id == payload.curriculum_id,
            TopicProgressRecord.topic_id == topic_id,
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Topic progress record not found.")

    record.status = payload.status
    record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)
    return TopicProgressResponse(
        student_id=record.student_id,
        curriculum_id=record.curriculum_id,
        topic_id=record.topic_id,
        topic_title=record.topic_title,
        status=record.status,
    )
