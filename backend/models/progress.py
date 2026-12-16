import json

from .database import get_db, utc_now


def complete_lesson(student_id, lesson_id):
    now = utc_now()
    connection = get_db()
    connection.execute(
        """
        INSERT INTO learning_progress (student_id, lesson_id, completed_at)
        VALUES (?, ?, ?)
        ON CONFLICT(student_id, lesson_id)
        DO UPDATE SET completed_at = excluded.completed_at
        """,
        (student_id, lesson_id, now),
    )
    connection.execute(
        """
        INSERT INTO student_learning_preferences
            (student_id, subject_slug, preference_score, learning_level, updated_at)
        SELECT ?, l.subject_slug, 10, p.learning_level, ?
        FROM lessons AS l
        JOIN student_profiles AS p ON p.student_id = ?
        WHERE l.id = ?
        ON CONFLICT(student_id, subject_slug) DO UPDATE SET
            preference_score = MIN(100, student_learning_preferences.preference_score + 10),
            updated_at = excluded.updated_at
        """,
        (student_id, now, student_id, lesson_id),
    )
    connection.commit()
    return get_db().execute(
        """
        SELECT lp.lesson_id, lp.status, lp.completed_at
        FROM learning_progress AS lp
        WHERE lp.student_id = ? AND lp.lesson_id = ?
        """,
        (student_id, lesson_id),
    ).fetchone()


def create_quiz_attempt(
    student_id, lesson_id, total_questions, correct_answers, answers
):
    connection = get_db()
    now = utc_now()
    cursor = connection.execute(
        """
        INSERT INTO quiz_attempts (
            student_id, lesson_id, total_questions, correct_answers,
            answers_json, completed_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            student_id,
            lesson_id,
            total_questions,
            correct_answers,
            json.dumps(answers, ensure_ascii=False),
            now,
        ),
    )
    connection.execute(
        """
        INSERT INTO student_learning_preferences
            (student_id, subject_slug, preference_score, learning_level, updated_at)
        SELECT ?, l.subject_slug, ?, p.learning_level, ?
        FROM lessons AS l
        JOIN student_profiles AS p ON p.student_id = ?
        WHERE l.id = ?
        ON CONFLICT(student_id, subject_slug) DO UPDATE SET
            preference_score = MIN(
                100,
                student_learning_preferences.preference_score + excluded.preference_score
            ),
            updated_at = excluded.updated_at
        """,
        (
            student_id,
            max(1, round(100 * correct_answers / total_questions)),
            now,
            student_id,
            lesson_id,
        ),
    )
    connection.commit()
    return {
        "id": cursor.lastrowid,
        "lesson_id": lesson_id,
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "score_percent": round(100 * correct_answers / total_questions),
        "completed_at": now,
    }


def get_student_progress(student_id):
    connection = get_db()
    lessons_completed = connection.execute(
        "SELECT COUNT(*) AS count FROM learning_progress WHERE student_id = ?",
        (student_id,),
    ).fetchone()["count"]
    quiz_summary = connection.execute(
        """
        SELECT COUNT(*) AS attempts,
               COALESCE(SUM(correct_answers), 0) AS correct_answers,
               COALESCE(SUM(total_questions), 0) AS total_questions
        FROM quiz_attempts
        WHERE student_id = ?
        """,
        (student_id,),
    ).fetchone()
    completed = connection.execute(
        """
        SELECT l.id AS lesson_id, l.title, l.subject_slug, s.name AS subject,
               lp.completed_at
        FROM learning_progress AS lp
        JOIN lessons AS l ON l.id = lp.lesson_id
        JOIN subjects AS s ON s.slug = l.subject_slug
        WHERE lp.student_id = ?
        ORDER BY lp.completed_at DESC
        """,
        (student_id,),
    ).fetchall()
    quizzes = connection.execute(
        """
        SELECT qa.id, qa.lesson_id, l.title AS lesson_title,
               qa.total_questions, qa.correct_answers,
               qa.completed_at
        FROM quiz_attempts AS qa
        JOIN lessons AS l ON l.id = qa.lesson_id
        WHERE qa.student_id = ?
        ORDER BY qa.completed_at DESC
        LIMIT 50
        """,
        (student_id,),
    ).fetchall()
    return {
        "lessons_completed": lessons_completed,
        "quiz_attempts": quiz_summary["attempts"],
        "correct_answers": quiz_summary["correct_answers"],
        "total_questions": quiz_summary["total_questions"],
        "completed_lessons": [dict(row) for row in completed],
        "recent_quiz_attempts": [dict(row) for row in quizzes],
    }


def get_recommendations(student_id, limit=3):
    rows = get_db().execute(
        """
        SELECT s.slug, s.name, s.description,
               COALESCE(p.preference_score, 0) AS preference_score,
               COUNT(lp.lesson_id) AS completed_count
        FROM subjects AS s
        LEFT JOIN student_learning_preferences AS p
            ON p.subject_slug = s.slug AND p.student_id = ?
        LEFT JOIN lessons AS l ON l.subject_slug = s.slug AND l.is_published = 1
        LEFT JOIN learning_progress AS lp
            ON lp.lesson_id = l.id AND lp.student_id = ?
        GROUP BY s.slug
        ORDER BY preference_score DESC, completed_count DESC, s.sort_order
        LIMIT ?
        """,
        (student_id, student_id, limit),
    ).fetchall()
    return [
        {
            "subject_slug": row["slug"],
            "subject": row["name"],
            "description": row["description"],
            "reason": (
                "Based on your learning activity."
                if row["preference_score"] or row["completed_count"]
                else "A good place to explore something new."
            ),
        }
        for row in rows
    ]
