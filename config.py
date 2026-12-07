"""Общие настройки для обеих версий бота (с памятью и без)."""

import os

from dotenv import load_dotenv

load_dotenv()

# ProxyAPI — OpenAI-совместимый прокси, поэтому используем стандартный SDK OpenAI
BASE_URL = os.getenv("PROXYAPI_BASE_URL", "https://api.proxyapi.ru/openai/v1")
API_KEY = os.getenv("PROXYAPI_KEY", "")
MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = "Ты полезный AI-ассистент. Отвечай по делу."

# Сколько пар «вопрос–ответ» хранит версия с памятью
MAX_HISTORY_PAIRS = int(os.getenv("MAX_HISTORY_PAIRS", "20"))


def build_client():
    """Создаёт клиент OpenAI, настроенный на ProxyAPI."""
    from openai import OpenAI

    if not API_KEY:
        raise RuntimeError(
            "Не задан PROXYAPI_KEY. Создайте .env на основе .env.example."
        )
    return OpenAI(api_key=API_KEY, base_url=BASE_URL)
