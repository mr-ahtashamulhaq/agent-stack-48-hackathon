from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import (
    LearningResourceRecord,
    QuizAttemptRecord,
    SavedChapterOutline,
    TopicMasteryRecord,
    TopicProgressRecord,
)
from app.schemas.assessment import (
    LearningHistoryResponse,
    MasterySummaryItem,
    PublicQuizQuestion,
    QuizAttemptSummary,
    StartSessionRequest,
    StartSessionResponse,
    SubmitQuizRequest,
    SubmitQuizResponse,
)
from app.services.adaptive_tutor import (
    generate_reteaching,
    generate_teaching_and_quiz,
    grade_quiz,
)
from app.services.resource_ids import topic_resource_id

router = APIRouter(prefix="/api/v1/learn", tags=["adaptive learning"])
MAX_ATTEMPTS = 3


def _find_topic_in_outline(
    outline_record: SavedChapterOutline,
    curriculum_id: int,
    topic_id: str,
) -> tuple[str, list[str]] | None:
    outline_data = outline_record.outline_data or {}
    subtopics_by_title = {
        t["title"]: list(t.get("subtopics") or [])
        for t in outline_data.get("topics") or []
        if isinstance(t, dict) and t.get("title")
    }
    ordered_topics = list(outline_data.get("ordered_topics") or []) or list(subtopics_by_title.keys())
    for title in ordered_topics:
        if topic_resource_id(curriculum_id, title) == topic_id:
            return title, subtopics_by_title.get(title, [])
    return None


@router.post("/start", response_model=StartSessionResponse, status_code=201)
def start_learning_session(
    payload: StartSessionRequest,
    db: Annotated[Session, Depends(get_db)],
) -> StartSessionResponse:
    outline_record = db.scalar(
        select(SavedChapterOutline).where(
            SavedChapterOutline.id == payload.curriculum_id,
            SavedChapterOutline.confirmed.is_(True),
        )
    )
    if outline_record is None:
        raise HTTPException(status_code=404, detail="Confirmed outline not found.")

    topic_info = _find_topic_in_outline(outline_record, payload.curriculum_id, payload.topic_id)
    if topic_info is None:
        raise HTTPException(status_code=404, detail="Topic not found in curriculum.")
    topic_title, subtopics = topic_info

    mastery = db.scalar(
        select(TopicMasteryRecord).where(
            TopicMasteryRecord.student_id == payload.student_id,
            TopicMasteryRecord.curriculum_id == payload.curriculum_id,
            TopicMasteryRecord.topic_id == payload.topic_id,
        )
    )
    last_attempt = db.scalar(
        select(QuizAttemptRecord)
        .where(
            QuizAttemptRecord.student_id == payload.student_id,
            QuizAttemptRecord.curriculum_id == payload.curriculum_id,
            QuizAttemptRecord.topic_id == payload.topic_id,
        )
        .order_by(QuizAttemptRecord.attempt_number.desc(), QuizAttemptRecord.id.desc())
    )
    attempt_number = (mastery.attempts_used if mastery else 0) + 1
    weak_concepts = list(last_attempt.weak_concepts) if last_attempt and last_attempt.weak_concepts else None

    try:
        generated = generate_teaching_and_quiz(topic_title, subtopics, weak_concepts=weak_concepts)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Could not generate quiz: {error}") from error

    attempt = QuizAttemptRecord(
        student_id=payload.student_id,
        curriculum_id=payload.curriculum_id,
        topic_id=payload.topic_id,
        attempt_number=attempt_number,
        questions=[q.model_dump() for q in generated.questions],
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return StartSessionResponse(
        attempt_id=attempt.id,
        attempt_number=attempt.attempt_number,
        topic_id=payload.topic_id,
        topic_title=topic_title,
        teaching=generated.teaching,
        questions=[
            PublicQuizQuestion(question=q.question, options=q.options)
            for q in generated.questions
        ],
    )


@router.post("/submit", response_model=SubmitQuizResponse)
def submit_quiz_answers(
    payload: SubmitQuizRequest,
    db: Annotated[Session, Depends(get_db)],
) -> SubmitQuizResponse:
    attempt = db.scalar(
        select(QuizAttemptRecord).where(
            QuizAttemptRecord.id == payload.attempt_id,
            QuizAttemptRecord.student_id == payload.student_id,
        )
    )
    if attempt is None:
        raise HTTPException(status_code=404, detail="Quiz attempt not found.")

    score, passed, weak_concepts, feedback = grade_quiz(attempt.questions, payload.answers)
    attempt.student_answers = payload.answers
    attempt.score = score
    attempt.passed = passed
    attempt.weak_concepts = weak_concepts
    attempt.feedback = feedback

    outline_record = db.get(SavedChapterOutline, attempt.curriculum_id)
    topic_title = attempt.topic_id
    if outline_record is not None:
        info = _find_topic_in_outline(outline_record, attempt.curriculum_id, attempt.topic_id)
        if info is not None:
            topic_title = info[0]

    mastery = db.scalar(
        select(TopicMasteryRecord).where(
            TopicMasteryRecord.student_id == payload.student_id,
            TopicMasteryRecord.curriculum_id == attempt.curriculum_id,
            TopicMasteryRecord.topic_id == attempt.topic_id,
        )
    )
    if mastery is None:
        mastery = TopicMasteryRecord(
            student_id=payload.student_id,
            curriculum_id=attempt.curriculum_id,
            topic_id=attempt.topic_id,
            topic_title=topic_title,
            mastery_level=score,
            attempts_used=attempt.attempt_number,
            needs_revision=False,
        )
        db.add(mastery)
    else:
        mastery.mastery_level = max(mastery.mastery_level, score)
        mastery.attempts_used = attempt.attempt_number
        mastery.updated_at = datetime.now(timezone.utc)

    reteaching = None
    suggested_resource = None
    if passed:
        next_action = "passed"
        mastery.needs_revision = False
        progress = db.scalar(
            select(TopicProgressRecord).where(
                TopicProgressRecord.student_id == payload.student_id,
                TopicProgressRecord.curriculum_id == attempt.curriculum_id,
                TopicProgressRecord.topic_id == attempt.topic_id,
            )
        )
        if progress is not None:
            progress.status = "completed"
            progress.updated_at = datetime.now(timezone.utc)
    elif attempt.attempt_number >= MAX_ATTEMPTS:
        next_action = "schedule_revision"
        mastery.needs_revision = True
    else:
        next_action = "reteach"
        try:
            reteaching = generate_reteaching(topic_title, weak_concepts)
        except Exception:
            reteaching = None
        resource = db.scalar(
            select(LearningResourceRecord)
            .where(
                LearningResourceRecord.curriculum_id == attempt.curriculum_id,
                LearningResourceRecord.topic_id == attempt.topic_id,
                LearningResourceRecord.verification_status == "verified",
            )
            .order_by(LearningResourceRecord.relevance_score.desc())
        )
        if resource is not None:
            suggested_resource = {
                "title": resource.title,
                "url": resource.final_url or resource.url,
                "domain": resource.domain,
            }

    db.commit()

    return SubmitQuizResponse(
        attempt_id=attempt.id,
        attempt_number=attempt.attempt_number,
        score=score,
        passed=passed,
        mastery_level=mastery.mastery_level,
        weak_concepts=weak_concepts,
        feedback=feedback,
        next_action=next_action,
        reteaching=reteaching,
        suggested_resource=suggested_resource,
    )


@router.get("/history/{student_id}/{curriculum_id}", response_model=LearningHistoryResponse)
def get_learning_history(
    student_id: str,
    curriculum_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> LearningHistoryResponse:
    mastery_rows = list(
        db.scalars(
            select(TopicMasteryRecord).where(
                TopicMasteryRecord.student_id == student_id,
                TopicMasteryRecord.curriculum_id == curriculum_id,
            )
        )
    )
    attempt_rows = list(
        db.scalars(
            select(QuizAttemptRecord)
            .where(
                QuizAttemptRecord.student_id == student_id,
                QuizAttemptRecord.curriculum_id == curriculum_id,
            )
            .order_by(QuizAttemptRecord.id.desc())
        )
    )
    return LearningHistoryResponse(
        student_id=student_id,
        curriculum_id=curriculum_id,
        mastery=[
            MasterySummaryItem(
                topic_id=row.topic_id,
                topic_title=row.topic_title,
                mastery_level=row.mastery_level,
                attempts_used=row.attempts_used,
                needs_revision=row.needs_revision,
            )
            for row in mastery_rows
        ],
        attempts=[
            QuizAttemptSummary(
                attempt_id=row.id,
                topic_id=row.topic_id,
                attempt_number=row.attempt_number,
                score=row.score,
                passed=row.passed,
                weak_concepts=row.weak_concepts,
            )
            for row in attempt_rows
        ],
    )
