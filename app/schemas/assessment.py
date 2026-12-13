from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TopicExplanation(BaseModel):
    topic_title: str = Field(min_length=1)
    simple_explanation: str = Field(min_length=1)
    analogy: str = Field(min_length=1)
    key_terms: list[str] = Field(default_factory=list)


class QuizQuestion(BaseModel):
    question: str = Field(min_length=1)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_answer: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    learning_objective: str = Field(min_length=1)


class TeachingAndQuizPayload(BaseModel):
    teaching: TopicExplanation
    questions: list[QuizQuestion] = Field(min_length=3, max_length=3)


class PublicQuizQuestion(BaseModel):
    question: str
    options: list[str]


class StartSessionRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    student_id: str = Field(min_length=1, max_length=100)
    curriculum_id: int = Field(ge=1)
    topic_id: str = Field(min_length=1, max_length=160)


class StartSessionResponse(BaseModel):
    attempt_id: int
    attempt_number: int
    topic_id: str
    topic_title: str
    teaching: TopicExplanation
    questions: list[PublicQuizQuestion]


class SubmitQuizRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    student_id: str = Field(min_length=1, max_length=100)
    attempt_id: int = Field(ge=1)
    answers: list[str] = Field(min_length=3, max_length=3)


class SubmitQuizResponse(BaseModel):
    attempt_id: int
    attempt_number: int
    score: int
    passed: bool
    mastery_level: int
    weak_concepts: list[str] = Field(default_factory=list)
    feedback: str
    next_action: Literal["passed", "reteach", "schedule_revision"]
    reteaching: TopicExplanation | None = None
    suggested_resource: dict | None = None


class MasterySummaryItem(BaseModel):
    topic_id: str
    topic_title: str
    mastery_level: int
    attempts_used: int
    needs_revision: bool


class QuizAttemptSummary(BaseModel):
    attempt_id: int
    topic_id: str
    attempt_number: int
    score: int | None
    passed: bool | None
    weak_concepts: list[str] = Field(default_factory=list)


class LearningHistoryResponse(BaseModel):
    student_id: str
    curriculum_id: int
    mastery: list[MasterySummaryItem] = Field(default_factory=list)
    attempts: list[QuizAttemptSummary] = Field(default_factory=list)
