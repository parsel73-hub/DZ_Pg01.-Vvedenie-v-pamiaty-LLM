"""Версия бота с долгосрочной памятью на SQLite.

Отличия от ``bot_with_memory.py`` (краткосрочная память в процессе):

- при запуске бот загружает сохранённый ранее контекст из базы;
- каждая реплика сохраняется в SQLite, поэтому память переживает перезапуск;
- контекст из базы добавляется в системный промпт при каждом запросе.
"""

import logging
from collections import deque

import db
from config import MAX_HISTORY_PAIRS, MODEL, SYSTEM_PROMPT, build_client

EXIT_COMMANDS = {"exit", "quit", "выход"}
# Команды принудительной очистки контекста (сброса памяти)
RESET_COMMANDS = {"/reset", "/clear", "сброс", "очистить память"}

# Сколько последних реплик загружать из базы при старте и в каждый промпт
CONTEXT_LIMIT = MAX_HISTORY_PAIRS * 2

logger = logging.getLogger(__name__)


def format_context_for_prompt(history: deque) -> str:
    """Преобразует историю диалога в текст для системного промпта."""
    lines = []
    for role, content in history:
        speaker = "Пользователь" if role == "user" else "Ассистент"
        lines.append(f"{speaker}: {content}")
    return "\n".join(lines)


def load_history(user_id: str) -> deque:
    """Загружает сохранённый контекст пользователя из базы."""
    rows = db.load_context(user_id, limit=CONTEXT_LIMIT)
    history = deque(maxlen=CONTEXT_LIMIT)
    history.extend(rows)
    if rows:
        logger.info("Загружено %s реплик из базы для %s", len(rows), user_id)
    return history


def ask(client, user_id: str, user_message: str) -> str:
    """Отправляет сообщение в модель с контекстом из базы данных."""
    history = load_history(user_id)

    system_prompt = SYSTEM_PROMPT
    if history:
        system_prompt += (
            "\n\nКонтекст предыдущего диалога (из базы данных):\n"
            + format_context_for_prompt(history)
        )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=1000,
        temperature=0.7,
    )
    answer = response.choices[0].message.content

    db.save_message(user_id, "user", user_message)
    db.save_message(user_id, "assistant", answer)
    return answer


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    db.init_db()
    client = build_client()
    user_id = "local"

    saved = len(db.load_context(user_id, limit=CONTEXT_LIMIT))
    print(
        f"Бот с долгосрочной памятью (SQLite: {db.DB_PATH.name}). "
        f"Загружено реплик: {saved}. "
        "Команды: '/reset' — сброс памяти, 'exit' — выход.\n"
    )

    while True:
        try:
            user_message = input("Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_message:
            continue
        if user_message.lower() in EXIT_COMMANDS:
            break
        if user_message.lower() in RESET_COMMANDS:
            deleted = db.clear_context(user_id)
            print(f"[память сброшена: удалено {deleted} реплик]\n")
            continue
        print(f"Бот: {ask(client, user_id, user_message)}\n")


if __name__ == "__main__":
    main()
