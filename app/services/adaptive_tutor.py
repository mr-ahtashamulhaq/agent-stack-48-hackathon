from app.schemas.assessment import TeachingAndQuizPayload, TopicExplanation
from app.services.llm import get_gemini_chat_model

PASS_THRESHOLD = 80


def generate_teaching_and_quiz(
    topic_title: str,
    subtopics: list[str],
    weak_concepts: list[str] | None = None,
) -> TeachingAndQuizPayload:
    """Generate a simple explanation, analogy, key terms, and 3-question quiz with answer key."""
    llm = get_gemini_chat_model().with_structured_output(TeachingAndQuizPayload)
    subtopic_text = ", ".join(subtopics) if subtopics else "core concepts"
    weakness_note = ""
    if weak_concepts:
        weakness_note = (
            f"The student previously struggled with: {', '.join(weak_concepts)}. "
            "Use a fresh analogy and write new questions targeting these concepts."
        )

    prompt = (
        f"You are a clear biology tutor teaching '{topic_title}' "
        f"(subtopics: {subtopic_text}). {weakness_note}\n"
        "1. Write a concise, beginner-friendly explanation.\n"
        "2. Give one memorable everyday analogy.\n"
        "3. List 3-5 key terms.\n"
        "4. Create exactly 3 multiple-choice questions, each with 4 options, "
        "an exact matching correct_answer from options, a brief explanation, "
        "and a short learning_objective."
    )
    return llm.invoke(prompt)


def generate_reteaching(
    topic_title: str,
    weak_concepts: list[str],
) -> TopicExplanation:
    """Generate a different explanation and analogy focused on missed concepts."""
    llm = get_gemini_chat_model().with_structured_output(TopicExplanation)
    concepts_text = ", ".join(weak_concepts) if weak_concepts else topic_title
    prompt = (
        f"The student missed quiz questions on '{topic_title}', specifically: {concepts_text}. "
        "Explain these weak concepts in a simpler, different way with a new everyday analogy "
        "and 3-5 key terms."
    )
    return llm.invoke(prompt)


def grade_quiz(
    questions: list[dict],
    student_answers: list[str],
) -> tuple[int, bool, list[str], str]:
    """Deterministically grade student answers against the stored answer key."""
    correct_count = 0
    weak_concepts: list[str] = []
    notes: list[str] = []

    for idx, (question, answer) in enumerate(zip(questions, student_answers), start=1):
        expected = str(question["correct_answer"]).strip()
        given = answer.strip()
        if given.casefold() == expected.casefold():
            correct_count += 1
        else:
            objective = str(question.get("learning_objective") or question["question"]).strip()
            if objective and objective not in weak_concepts:
                weak_concepts.append(objective)
            notes.append(f"Q{idx}: Correct answer is '{expected}'. {question.get('explanation', '')}")

    score = round((correct_count / len(questions)) * 100) if questions else 0
    passed = score >= PASS_THRESHOLD
    if passed:
        feedback = f"Great job! You scored {score}% ({correct_count}/{len(questions)})."
    else:
        feedback = f"You scored {score}% ({correct_count}/{len(questions)}). " + " ".join(notes)

    return score, passed, weak_concepts, feedback
