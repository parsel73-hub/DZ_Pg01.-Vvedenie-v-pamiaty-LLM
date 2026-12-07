"""Версия бота С памятью (аналог «Рыбки Немо»).

Хранит последние MAX_HISTORY_PAIRS пар «вопрос–ответ» в памяти процесса
и добавляет историю в системный промпт при каждом запросе к модели.
"""

from collections import defaultdict, deque

from config import MAX_HISTORY_PAIRS, MODEL, SYSTEM_PROMPT, build_client

EXIT_COMMANDS = {"exit", "quit", "выход"}
# Команды принудительной очистки контекста (сброса памяти)
RESET_COMMANDS = {"/reset", "/clear", "сброс", "очистить память"}

# История по пользователю: список пар (вопрос, ответ)
user_histories: dict[str, deque] = defaultdict(
    lambda: deque(maxlen=MAX_HISTORY_PAIRS)
)


def format_context_for_prompt(history: deque) -> str:
    """Преобразует историю диалога в текст для системного промпта."""
    lines = []
    for question, answer in history:
        lines.append(f"Пользователь: {question}")
        lines.append(f"Ассистент: {answer}")
    return "\n".join(lines)


def ask(client, user_id: str, user_message: str) -> str:
    """Отправляет сообщение в модель с учётом предыдущего диалога."""
    history = user_histories[user_id]

    system_prompt = SYSTEM_PROMPT
    if history:
        system_prompt += (
            "\n\nКонтекст предыдущего диалога:\n"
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

    history.append((user_message, answer))
    return answer


def main() -> None:
    client = build_client()
    user_id = "local"
    print(
        f"Бот С памятью (до {MAX_HISTORY_PAIRS} пар сообщений). "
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
            removed = len(user_histories[user_id])
            user_histories[user_id].clear()
            print(f"[память сброшена: удалено {removed} пар]\n")
            continue
        print(f"Бот: {ask(client, user_id, user_message)}\n")


if __name__ == "__main__":
    main()
