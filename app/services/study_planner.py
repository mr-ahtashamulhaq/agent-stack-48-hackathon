from datetime import date, timedelta
from math import ceil

from app.services.resource_ids import topic_resource_id


def build_study_schedule(
    curriculum_id: int,
    ordered_topics: list[str],
    exam_date: date,
    daily_minutes: int,
    completed_topic_ids: set[str],
    today: date | None = None,
) -> tuple[int, list[dict]]:
    """Distribute uncompleted topics across days before exam_date in prerequisite order."""
    current_date = today or date.today()
    days_remaining = (exam_date - current_date).days
    if days_remaining < 1:
        raise ValueError("Exam date must be at least 1 day in the future.")

    pending_topics = []
    for title in ordered_topics:
        tid = topic_resource_id(curriculum_id, title)
        if tid not in completed_topic_ids:
            pending_topics.append((tid, title))

    # Reserve the final day for revision when there are at least 2 days and pending topics exist.
    study_days_count = days_remaining - 1 if (days_remaining >= 2 and pending_topics) else days_remaining
    days: list[dict] = []

    if pending_topics:
        topics_per_day = ceil(len(pending_topics) / study_days_count)
        cursor = 0
        for day_idx in range(study_days_count):
            chunk = pending_topics[cursor : cursor + topics_per_day]
            cursor += topics_per_day
            if not chunk:
                continue
            per_topic_minutes = max(15, daily_minutes // len(chunk))
            sessions = [
                {
                    "topic_id": tid,
                    "topic_title": title,
                    "estimated_minutes": per_topic_minutes,
                    "is_revision": False,
                    "status": "pending",
                }
                for tid, title in chunk
            ]
            days.append(
                {
                    "day_number": len(days) + 1,
                    "study_date": (current_date + timedelta(days=day_idx)).isoformat(),
                    "total_minutes": sum(s["estimated_minutes"] for s in sessions),
                    "sessions": sessions,
                }
            )

    if days_remaining >= 2 or not pending_topics:
        revision_date = (current_date + timedelta(days=days_remaining - 1)).isoformat()
        days.append(
            {
                "day_number": len(days) + 1,
                "study_date": revision_date,
                "total_minutes": daily_minutes,
                "sessions": [
                    {
                        "topic_id": f"{curriculum_id}:revision",
                        "topic_title": "Revision and practice quiz",
                        "estimated_minutes": daily_minutes,
                        "is_revision": True,
                        "status": "pending",
                    }
                ],
            }
        )

    return days_remaining, days
