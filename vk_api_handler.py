# vk_api_handler.py - Функции для работы с VK API

import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType
from config import TOKEN, GROUP_ID  # ⭐ ДОБАВЛЕН GROUP_ID
from logger import logger

vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
logger.info("✅ VK API инициализирован")


def check_subscription(user_id):
    """
    Проверяет, подписан ли пользователь на группу VK.
    Возвращает True, если подписан, False — если нет.
    При ошибке API возвращает True (чтобы не блокировать пользователя).
    """
    try:
        from config import GROUP_ID
        # Вызов метода groups.isMember через VK API
        response = vk_session.method('groups.isMember', {
            'group_id': GROUP_ID,
            'user_id': user_id
        })
        # API возвращает 1 если участник, 0 если нет
        return bool(response)
    except Exception as e:
        logger.error(f"[{user_id}] Ошибка проверки подписки: {e}")
        # При ошибке API — считаем подписку подтверждённой (не блокируем пользователя)
        return True


def send_message(user_id, message, keyboard=None):
    """Отправляет сообщение пользователю с подробным логированием"""
    try:
        params = {
            'user_id': user_id,
            'message': message,
            'random_id': 0
        }
        
        if keyboard:
            params['keyboard'] = keyboard
        
        vk.messages.send(**params)
        logger.info(f"[{user_id}] ✅ Сообщение успешно отправлено")
        
    except vk_api.exceptions.ApiError as e:
        logger.error(f"[{user_id}] ❌ VK API ошибка: {e}")
    except Exception as e:
        logger.error(f"[{user_id}] ❌ Неизвестная ошибка отправки: {e}", exc_info=True)


def get_vk_login(user_id):
    try:
        user_info = vk.users.get(user_ids=user_id)
        if user_info:
            return user_info[0].get('screen_name', f"id{user_id}")
        return f"id{user_id}"
    except Exception as e:
        logger.error(f"[{user_id}] Ошибка получения логина: {e}")
        return f"id{user_id}"
