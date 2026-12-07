"""Модуль работы с SQLite для долгосрочной памяти бота.

Хранит тезисы диалога по каждому пользователю в отдельной таблице
``user_<id>``. Каждая запись — одна реплика (роль + текст).
"""

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).with_name("bot_database.db")

logger = logging.getLogger(__name__)


@contextmanager
def _connect():
    """Открывает соединение с базой и закрывает его после работы."""
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _table_name(user_id: str) -> str:
    """Возвращает безопасное имя таблицы для пользователя."""
    safe = "".join(ch for ch in str(user_id) if ch.isalnum() or ch == "_")
    return f"user_{safe}"


def init_db() -> None:
    """Создаёт файл базы (если его нет). Таблицы создаются по пользователям."""
    with _connect() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS meta "
            "(key TEXT PRIMARY KEY, value TEXT)"
        )
    logger.info("База данных готова: %s", DB_PATH)


def ensure_user_table(user_id: str) -> None:
    """Создаёт таблицу пользователя при первом обращении."""
    table = _table_name(user_id)
    with _connect() as conn:
        conn.execute(
            f"CREATE TABLE IF NOT EXISTS {table} ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "role TEXT NOT NULL, "
            "content TEXT NOT NULL, "
            "created_at TEXT NOT NULL DEFAULT (datetime('now'))"
            ")"
        )


def save_message(user_id: str, role: str, content: str) -> None:
    """Сохраняет одну реплику диалога (роль: 'user' или 'assistant')."""
    ensure_user_table(user_id)
    table = _table_name(user_id)
    with _connect() as conn:
        conn.execute(
            f"INSERT INTO {table} (role, content) VALUES (?, ?)",
            (role, content),
        )
    logger.info("Сохранено сообщение пользователя %s [%s]", user_id, role)


def load_context(user_id: str, limit: int = 40) -> list[tuple[str, str]]:
    """Загружает последние реплики пользователя в хронологическом порядке."""
    table = _table_name(user_id)
    with _connect() as conn:
        exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table,),
        ).fetchone()
        if not exists:
            return []
        rows = conn.execute(
            f"SELECT role, content FROM {table} ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return list(reversed(rows))


def get_all_theses(user_id: str) -> list[str]:
    """Возвращает все тезисы (роль 'thesis') пользователя."""
    table = _table_name(user_id)
    with _connect() as conn:
        exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table,),
        ).fetchone()
        if not exists:
            return []
        rows = conn.execute(
            f"SELECT content FROM {table} WHERE role = 'thesis' ORDER BY id"
        ).fetchall()
    return [row[0] for row in rows]


def clear_context(user_id: str) -> int:
    """Удаляет всю историю пользователя. Возвращает число удалённых строк."""
    table = _table_name(user_id)
    with _connect() as conn:
        exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table,),
        ).fetchone()
        if not exists:
            return 0
        cur = conn.execute(f"DELETE FROM {table}")
        deleted = cur.rowcount
    logger.info("Очищен контекст пользователя %s (%s строк)", user_id, deleted)
    return deleted
