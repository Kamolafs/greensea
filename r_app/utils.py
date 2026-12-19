import requests as r
from django.conf import settings
import logging
import re

logger = logging.getLogger(__name__)


def clean_phone(phone: str) -> str:
    """ Очищает номер телефона от пробелов, скобок, дефисов и ведущего плюса """
    if not phone:
        return ""
    return re.sub(r"[^\d]", "", phone)


def format_phone(phone: str) -> str:
    """ Форматирует очищенный номер телефона для красивого отображения """
    cleaned = clean_phone(phone)
    if len(cleaned) == 12 and cleaned.startswith("998"):
        return f"+{cleaned[:3]} ({cleaned[3:5]}) {cleaned[5:8]}-{cleaned[8:10]}-{cleaned[10:]}"
    return f"+{cleaned}" if cleaned else ""


def send_msg(message: str) -> None:
    """ Отправляет HTML-сообщение в Telegram-бот """
    token = getattr(settings, 'TG_TOKEN', None)
    user_id = getattr(settings, 'TG_CHAT_ID', None)

    if not token or not user_id:
        logger.warning("TG_TOKEN или TG_CHAT_ID не заданы в settings.py. Сообщение не отправлено.")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = {
        "chat_id": user_id,
        "text": message,
        "parse_mode": "HTML",
    }

    try:
        response = r.post(url, data=data, timeout=5)
        response.raise_for_status()
    except r.RequestException as e:
        logger.error(f"Ошибка отправки сообщения в Telegram: {e}")



