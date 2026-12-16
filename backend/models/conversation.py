import uuid

from .database import get_db, utc_now


def create_conversation(student_id, subject_slug, title):
    connection = get_db()
    conversation_id = str(uuid.uuid4())
    now = utc_now()
    connection.execute(
        """
        INSERT INTO ai_conversations
            (id, student_id, subject_slug, title, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (conversation_id, student_id, subject_slug, title, now, now),
    )
    connection.commit()
    return get_conversation(student_id, conversation_id)


def get_conversation(student_id, conversation_id):
    row = get_db().execute(
        """
        SELECT c.id, c.subject_slug, c.title, c.created_at, c.updated_at,
               s.name AS subject
        FROM ai_conversations AS c
        LEFT JOIN subjects AS s ON s.slug = c.subject_slug
        WHERE c.id = ? AND c.student_id = ?
        """,
        (conversation_id, student_id),
    ).fetchone()
    return dict(row) if row else None


def list_conversations(student_id, limit=50):
    rows = get_db().execute(
        """
        SELECT c.id, c.subject_slug, c.title, c.created_at, c.updated_at,
               s.name AS subject
        FROM ai_conversations AS c
        LEFT JOIN subjects AS s ON s.slug = c.subject_slug
        WHERE c.student_id = ?
        ORDER BY c.updated_at DESC
        LIMIT ?
        """,
        (student_id, limit),
    ).fetchall()
    return [dict(row) for row in rows]


def list_messages(student_id, conversation_id, limit=50):
    if not get_conversation(student_id, conversation_id):
        return None
    rows = get_db().execute(
        """
        SELECT m.id, m.role, m.content, m.created_at
        FROM ai_conversation_messages AS m
        JOIN ai_conversations AS c ON c.id = m.conversation_id
        WHERE c.id = ? AND c.student_id = ?
        ORDER BY m.id DESC
        LIMIT ?
        """,
        (conversation_id, student_id, limit),
    ).fetchall()
    return [dict(row) for row in reversed(rows)]


def add_message(conversation_id, role, content):
    connection = get_db()
    now = utc_now()
    cursor = connection.execute(
        """
        INSERT INTO ai_conversation_messages (conversation_id, role, content, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (conversation_id, role, content, now),
    )
    connection.execute(
        "UPDATE ai_conversations SET updated_at = ? WHERE id = ?",
        (now, conversation_id),
    )
    connection.commit()
    return {
        "id": cursor.lastrowid,
        "role": role,
        "content": content,
        "created_at": now,
    }
