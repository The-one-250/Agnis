from .database import get_db


def list_subjects():
    rows = get_db().execute(
        """
        SELECT slug, name, description
        FROM subjects
        ORDER BY sort_order
        """
    ).fetchall()
    return [dict(row) for row in rows]


def list_lessons(subject_slug=None, difficulty=None):
    query = """
        SELECT l.id, l.slug, l.subject_slug, s.name AS subject,
               l.title, l.summary, l.difficulty, l.duration_minutes,
               l.order_index
        FROM lessons AS l
        JOIN subjects AS s ON s.slug = l.subject_slug
        WHERE l.is_published = 1
    """
    params = []
    if subject_slug:
        query += " AND l.subject_slug = ?"
        params.append(subject_slug)
    if difficulty:
        query += " AND l.difficulty = ?"
        params.append(difficulty)
    query += " ORDER BY s.sort_order, l.order_index, l.id"
    return [dict(row) for row in get_db().execute(query, params).fetchall()]


def get_lesson(lesson_id):
    row = get_db().execute(
        """
        SELECT l.id, l.slug, l.subject_slug, s.name AS subject,
               l.title, l.summary, l.content, l.difficulty,
               l.duration_minutes, l.order_index
        FROM lessons AS l
        JOIN subjects AS s ON s.slug = l.subject_slug
        WHERE l.id = ? AND l.is_published = 1
        """,
        (lesson_id,),
    ).fetchone()
    return dict(row) if row else None
