from .database import get_db, utc_now


def create_student(email, password_hash, display_name):
    connection = get_db()
    now = utc_now()
    cursor = connection.execute(
        """
        INSERT INTO students (email, password_hash, created_at, updated_at)
        VALUES (?, ?, ?, ?)
        """,
        (email, password_hash, now, now),
    )
    student_id = cursor.lastrowid
    connection.execute(
        """
        INSERT INTO student_profiles
            (student_id, display_name, created_at, updated_at)
        VALUES (?, ?, ?, ?)
        """,
        (student_id, display_name, now, now),
    )
    connection.commit()
    return get_student_by_id(student_id)


def get_student_by_email(email):
    return get_db().execute(
        """
        SELECT s.id, s.email, s.password_hash, s.created_at,
               p.display_name, p.learning_level
        FROM students AS s
        JOIN student_profiles AS p ON p.student_id = s.id
        WHERE s.email = ?
        """,
        (email,),
    ).fetchone()


def get_student_by_id(student_id):
    return get_db().execute(
        """
        SELECT s.id, s.email, s.created_at,
               p.display_name, p.learning_level
        FROM students AS s
        JOIN student_profiles AS p ON p.student_id = s.id
        WHERE s.id = ?
        """,
        (student_id,),
    ).fetchone()


def update_student_profile(student_id, display_name=None, learning_level=None):
    fields = []
    values = []
    if display_name is not None:
        fields.append("display_name = ?")
        values.append(display_name)
    if learning_level is not None:
        fields.append("learning_level = ?")
        values.append(learning_level)
    if fields:
        fields.append("updated_at = ?")
        values.extend((utc_now(), student_id))
        get_db().execute(
            f"UPDATE student_profiles SET {', '.join(fields)} WHERE student_id = ?",
            values,
        )
        get_db().commit()
    return get_student_by_id(student_id)
