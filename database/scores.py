from database.connection import get_db


def upsert_score(user_id: int, username: str, correct: int, attempts: int):
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO scores (user_id, username, total_correct, total_attempts, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                total_correct = total_correct + excluded.total_correct,
                total_attempts = total_attempts + excluded.total_attempts,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, username, correct, attempts),
        )


def get_leaderboard(limit: int = 10):
    with get_db() as conn:
        return conn.execute(
            """
            SELECT username, total_correct, total_attempts
            FROM scores
            ORDER BY total_correct DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def get_user_stats(user_id: int):
    with get_db() as conn:
        return conn.execute(
            """
            SELECT username, total_correct, total_attempts
            FROM scores WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
