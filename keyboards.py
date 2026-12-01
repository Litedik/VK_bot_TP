# keyboards.py - Все клавиатуры бота в одном месте

from vk_api.keyboard import VkKeyboard, VkKeyboardColor
from config import GROUP_LINK

LINK_PAGE_URL = 'https://trubnik.info/profile/linkbot?featured=vk'


def create_consent_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('✅ Да, согласен', color=VkKeyboardColor.POSITIVE)
    keyboard.add_line()
    keyboard.add_button('❌ Нет, не согласен', color=VkKeyboardColor.NEGATIVE)
    return keyboard.get_keyboard()


def create_subscription_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('✅ Я подписался', color=VkKeyboardColor.POSITIVE)
    keyboard.add_line()
    keyboard.add_button('❌ Отказаться', color=VkKeyboardColor.NEGATIVE)
    return keyboard.get_keyboard()


def create_link_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_openlink_button(label='🔑 Получить код для привязки', link=LINK_PAGE_URL)
    keyboard.add_line()
    keyboard.add_button('🏠 В меню', color=VkKeyboardColor.PRIMARY)
    return keyboard.get_keyboard()


def create_main_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('⚙️ Настройки уведомлений', color=VkKeyboardColor.SECONDARY)
    keyboard.add_line()
    keyboard.add_button('🔗 Мой профиль', color=VkKeyboardColor.SECONDARY)
    return keyboard.get_keyboard()


def create_settings_keyboard(settings):
    """
    ⭐ ДИНАМИЧЕСКАЯ клавиатура настроек.
    Кнопки перехода в подменю времени отображаются ТОЛЬКО
    если соответствующий тип уведомлений включён.
    """
    keyboard = VkKeyboard(one_time=False)

    # Основные переключатели
    keyboard.add_button(f"📊 Прогнозы: {'✅' if settings['notify_forecast'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"💬 Сообщения чата: {'✅' if settings['notify_chat'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🏑 Фэнтези: {'✅' if settings['notify_fantasy'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()

    # ⭐ Кнопка подменю матчей — только если прогнозы ВКЛЮЧЕНЫ
    if settings['notify_forecast']:
        keyboard.add_button('⏰ Напоминания о матчах →', color=VkKeyboardColor.SECONDARY)
        keyboard.add_line()

    # ⭐ Кнопка подменю фэнтези — только если фэнтези ВКЛЮЧЕНО
    if settings['notify_fantasy']:
        keyboard.add_button('🏑 Напоминания о фэнтези →', color=VkKeyboardColor.SECONDARY)
        keyboard.add_line()

    keyboard.add_button('🔙 Назад в меню', color=VkKeyboardColor.NEGATIVE)
    return keyboard.get_keyboard()


def create_settings_reminders_keyboard(settings):
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('⏰ За сколько часов до матча:', color=VkKeyboardColor.SECONDARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 1 час: {'✅' if settings['notify_1h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 2 часа: {'✅' if settings['notify_2h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 5 часов: {'✅' if settings['notify_5h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 12 часов: {'✅' if settings['notify_12h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 24 часа: {'✅' if settings['notify_24h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button('🔙 К настройкам', color=VkKeyboardColor.NEGATIVE)
    return keyboard.get_keyboard()


def create_fantasy_reminders_keyboard(settings):
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('⏰ За сколько часов до дедлайна:', color=VkKeyboardColor.SECONDARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 1 час: {'✅' if settings['notify_fantasy_1h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 2 часа: {'✅' if settings['notify_fantasy_2h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 3 часа: {'✅' if settings['notify_fantasy_3h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 6 часов: {'✅' if settings['notify_fantasy_6h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 12 часов: {'✅' if settings['notify_fantasy_12h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button(f"🔔 За 24 часа: {'✅' if settings['notify_fantasy_24h'] else '❌'}", color=VkKeyboardColor.PRIMARY)
    keyboard.add_line()
    keyboard.add_button('✅ Готово', color=VkKeyboardColor.POSITIVE)
    return keyboard.get_keyboard()


def create_profile_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('🔓 Отвязать аккаунт', color=VkKeyboardColor.NEGATIVE)
    keyboard.add_line()
    keyboard.add_button('🔙 Назад', color=VkKeyboardColor.PRIMARY)
    return keyboard.get_keyboard()


def create_unlink_confirm_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('✅ Да, отвязать', color=VkKeyboardColor.NEGATIVE)
    keyboard.add_line()
    keyboard.add_button('❌ Нет, отмена', color=VkKeyboardColor.PRIMARY)
    return keyboard.get_keyboard()

# ============================================
# ⭐ АДМИН-КЛАВИАТУРЫ
# ============================================

def create_admin_main_keyboard():
    """Главное меню АДМИНА: обычные кнопки + Статус и Пользователи"""
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('⚙️ Настройки уведомлений', color=VkKeyboardColor.SECONDARY)
    keyboard.add_line()
    keyboard.add_button('🔗 Мой профиль', color=VkKeyboardColor.SECONDARY)
    keyboard.add_line()
    keyboard.add_button('📊 Статус', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('👥 Пользователи', color=VkKeyboardColor.PRIMARY)
    return keyboard.get_keyboard()


def create_admin_back_keyboard():
    """Клавиатура для экранов Статус / Пользователи"""
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button('🔙 Назад', color=VkKeyboardColor.PRIMARY)
    return keyboard.get_keyboard()
