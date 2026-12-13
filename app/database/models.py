from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SavedChapterOutline(Base):
    __tablename__ = "chapter_outlines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chapter_title: Mapped[str | None] = mapped_column(String(300), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(100), nullable=True)
    outline_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class LearningResourceRecord(Base):
    __tablename__ = "learning_resources"
    __table_args__ = (
        UniqueConstraint(
            "curriculum_id",
            "topic_id",
            "url_hash",
            name="uq_learning_resource_curriculum_topic_url",
        ),
    )

    resource_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    curriculum_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    url_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    topic_title: Mapped[str] = mapped_column(String(300), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    final_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str] = mapped_column(String(253), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    resource_type: Mapped[str] = mapped_column(String(30), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False)
    relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    topic_coverage: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    scientific_accuracy_indicators: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    evaluation_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    suitable_for_learning: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False)
    verification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_trust_level: Mapped[str] = mapped_column(String(40), nullable=False)
    evaluation_status: Mapped[str] = mapped_column(String(30), nullable=False)
    evaluation_notes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    researched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class TopicResearchRecord(Base):
    __tablename__ = "topic_research"
    __table_args__ = (
        UniqueConstraint("curriculum_id", "topic_id", name="uq_topic_research_curriculum_topic"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    curriculum_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(160), nullable=False)
    topic_title: Mapped[str] = mapped_column(String(300), nullable=False)
    research_status: Mapped[str] = mapped_column(String(30), nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    researched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class ResourceSearchCache(Base):
    __tablename__ = "resource_search_cache"

    query_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    results: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class StudentProfile(Base):
    __tablename__ = "students"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    exam_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    daily_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class StudyPlanRecord(Base):
    __tablename__ = "study_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    curriculum_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    exam_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    daily_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    plan_days: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class TopicProgressRecord(Base):
    __tablename__ = "topic_progress"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "curriculum_id",
            "topic_id",
            name="uq_topic_progress_student_curriculum_topic",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    curriculum_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(160), nullable=False)
    topic_title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class QuizAttemptRecord(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    curriculum_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    student_answers: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    weak_concepts: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class TopicMasteryRecord(Base):
    __tablename__ = "mastery_records"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "curriculum_id",
            "topic_id",
            name="uq_mastery_student_curriculum_topic",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    curriculum_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(160), nullable=False)
    topic_title: Mapped[str] = mapped_column(String(300), nullable=False)
    mastery_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    attempts_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    needs_revision: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
