from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GenerateStudyPlanRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    student_id: str = Field(min_length=1, max_length=100)
    student_name: str = Field(min_length=1, max_length=200)
    curriculum_id: int = Field(ge=1)
    exam_date: date
    daily_minutes: int = Field(ge=10, le=720)


class StudySessionItem(BaseModel):
    topic_id: str
    topic_title: str
    estimated_minutes: int
    is_revision: bool = False
    status: Literal["pending", "completed"] = "pending"


class StudyDayPlan(BaseModel):
    day_number: int
    study_date: date
    total_minutes: int
    sessions: list[StudySessionItem] = Field(default_factory=list)


class StudyPlanResponse(BaseModel):
    plan_id: int
    student_id: str
    student_name: str
    curriculum_id: int
    exam_date: date
    daily_minutes: int
    days_remaining: int
    completed_count: int
    total_topics: int
    days: list[StudyDayPlan] = Field(default_factory=list)


class TopicProgressUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    curriculum_id: int = Field(ge=1)
    status: Literal["pending", "completed"]


class TopicProgressResponse(BaseModel):
    student_id: str
    curriculum_id: int
    topic_id: str
    topic_title: str
    status: Literal["pending", "completed"]
