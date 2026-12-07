"""Версия бота БЕЗ памяти (аналог «Рыбки Дори»).

Каждое сообщение пользователя отправляется в модель отдельным запросом.
История диалога не сохраняется и не передаётся, поэтому модель не видит
предыдущие реплики.
"""

from config import MODEL, SYSTEM_PROMPT, build_client

EXIT_COMMANDS = {"exit", "quit", "выход"}


def ask(client, user_message: str) -> str:
    """Отправляет одиночное сообщение в модель без контекста."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        max_tokens=1000,
        temperature=0.7,
    )
    return response.choices[0].message.content


def main() -> None:
    client = build_client()
    print("Бот БЕЗ памяти. Введите 'exit' для выхода.\n")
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
        print(f"Бот: {ask(client, user_message)}\n")


if __name__ == "__main__":
    main()
