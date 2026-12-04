# bot.py - Основная логика VK-бота (+ админ-панель: Статус, Пользователи, уведомления админам)
# ⭐ Принудительная проверка подписки при каждом входе в меню

from datetime import datetime
from vk_api.longpoll import VkLongPoll, VkEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor

from config import (
    GROUP_LINK, ADMIN_IDS, CHAT_INTERVAL, FORECAST_INTERVAL, FANTASY_INTERVAL,
    STATE_CONSENT, STATE_CHECK_SUB, STATE_WAIT_CODE,
    STATE_LINKED, STATE_SETTINGS, STATE_SETTINGS_REMINDERS,
    STATE_SETTINGS_FANTASY, STATE_UNLINK_CONFIRM
)
from database import (
    init_db, get_user_state, set_user_state, save_linked_user,
    get_linked_user_by_vk_id, delete_user_data, is_user_linked,
    get_notification_settings, toggle_notification_setting,
    get_linked_users_count, get_recent_linked_users
)
from vk_api_handler import vk_session, check_subscription, send_message, get_vk_login
from site_api import link_account_on_site, unlink_account_on_site
from keyboards import (
    create_consent_keyboard, create_subscription_keyboard,
    create_link_keyboard, create_main_keyboard,
    create_settings_keyboard, create_settings_reminders_keyboard,
    create_fantasy_reminders_keyboard,
    create_profile_keyboard, create_unlink_confirm_keyboard,
    create_admin_main_keyboard, create_admin_back_keyboard
)
from scheduler import start_scheduler
import bot_stats
from logger import logger

longpoll = VkLongPoll(vk_session)

KIND_RU = {'chat': 'чат', 'forecasts': 'прогнозы', 'fantasy': 'фэнтези'}


def is_admin(user_id):
    return user_id in ADMIN_IDS


def main_keyboard_for(user_id):
    return create_admin_main_keyboard() if is_admin(user_id) else create_main_keyboard()


# ============================================
# УВЕДОМЛЕНИЯ АДМИНАМ
# ============================================

def notify_admins(text, keyboard=None):
    for admin_id in ADMIN_IDS:
        try:
            send_message(admin_id, text, keyboard)
        except Exception as e:
            logger.error(f"Не удалось уведомить админа {admin_id}: {e}")


def notify_admins_link(vk_id, site_id, site_name):
    from config import SITE_PROFILE_URL
    profile_url = SITE_PROFILE_URL.replace('{site_id}', str(site_id))

    kb = VkKeyboard(one_time=True)
    kb.add_openlink_button('👤 Профиль на сайте', profile_url)
    kb.add_line()
    kb.add_openlink_button('🌐 Открыть сайт', 'https://trubnik.info')

    msg = (f"👤 Профиль привязан\n——————————————\n"
           f"VK ID: {vk_id}\nПрофиль сайта: {site_name} (ID {site_id})")
    notify_admins(msg, kb.get_keyboard())


def notify_admins_unlink(vk_id, site_id, site_name):
    kb = VkKeyboard(one_time=True)
    kb.add_openlink_button('🌐 Открыть сайт', 'https://trubnik.info')
    msg = (f"🔓 Профиль отвязан\n——————————————\n"
           f"VK ID: {vk_id}\nПрофиль сайта: {site_name or '?'} (ID {site_id if site_id is not None else '?'})")
    notify_admins(msg, kb.get_keyboard())


# ============================================
# АДМИН-ЭКРАНЫ
# ============================================

def show_status_screen(user_id):
    stats = bot_stats.get_stats()
    now = datetime.now(bot_stats.EKB_TZ)
    msg = (
        f"📊 Состояние бота\n——————————————\n"
        f"Время: Екатеринбург (UTC+5), сейчас {now.strftime('%d.%m.%Y %H:%M:%S')}\n\n"
        f"Последняя проверка чата: {bot_stats.fmt_dt(stats['chat'])}\n"
        f"Последняя проверка прогнозов: {bot_stats.fmt_dt(stats['forecasts'])}\n"
        f"Последняя проверка фэнтези: {bot_stats.fmt_dt(stats['fantasy'])}\n"
    )
    err = stats['last_error']
    if err:
        dt, kind, text = err
        msg += f"Последняя ошибка: {bot_stats.fmt_dt(dt)} | {KIND_RU.get(kind, kind)}: {text}\n"
    else:
        msg += "Последняя ошибка: нет\n"
    msg += (f"\nИнтервал опроса: чат каждые {CHAT_INTERVAL} с, "
            f"прогнозы каждые {FORECAST_INTERVAL} с, фэнтези каждые {FANTASY_INTERVAL} с.")
    send_message(user_id, msg, create_admin_back_keyboard())
    logger.info(f"[{user_id}] Админ открыл Статус")


def show_users_screen(user_id):
    count = get_linked_users_count()
    recent = get_recent_linked_users(5)
    msg = f"👥 Пользователи\n——————————————\nПривязано профилей: {count}\n\n"
    if recent:
        msg += "Последние привязанные профили:\n"
        for u in recent:
            msg += f"• {u['site_name']} (ID сайта {u['site_id']}, VK {u['vk_id']})\n"
    else:
        msg += "Пока никто не привязан."
    send_message(user_id, msg, create_admin_back_keyboard())
    logger.info(f"[{user_id}] Админ открыл Пользователи")


# ============================================
# ОБЫЧНЫЕ ЭКРАНЫ
# ============================================

def show_consent_screen(user_id):
    set_user_state(user_id, STATE_CONSENT)
    msg = "👋 Привет! Я бот ХК «СКА-Уральский Трубник».\n\nДля работы с ботом нам необходимо обрабатывать ваши данные (VK ID, имя профиля).\n\n❓ Разрешаете ли вы обработку ваших персональных данных?"
    send_message(user_id, msg, create_consent_keyboard())


def show_subscription_screen(user_id):
    if check_subscription(user_id):
        show_link_screen(user_id)
    else:
        send_message(user_id, f"⚠️ Вы еще не подписаны на нашу группу.\nПожалуйста, подпишитесь: {GROUP_LINK}\n\nЗатем нажмите кнопку ниже.", create_subscription_keyboard())


def show_link_screen(user_id):
    set_user_state(user_id, STATE_WAIT_CODE)
    msg = (
        "👋 Привет! Я бот ХК «СКА-Уральский Трубник».\n\n"
        "🔗 Давайте свяжем ваш профиль ВК с аккаунтом на сайте trubnik.info.\n\n"
        "👇 Нажмите кнопку ниже, чтобы получить код привязки.\n"
        "После получения кода — отправьте его мне следующим сообщением."
    )
    send_message(user_id, msg, create_link_keyboard())


def show_main_screen(user_id):
    user_data = get_linked_user_by_vk_id(user_id)
    display_name = user_data['site_name'] if user_data and user_data['site_name'] else (user_data['vk_login'] if user_data else 'друг')
    msg = f"👋 Рад вас снова видеть, {display_name}!\nВаш аккаунт связан с сайтом.\n\nВыберите действие:"
    send_message(user_id, msg, main_keyboard_for(user_id))


def show_profile_screen(user_id):
    user_data = get_linked_user_by_vk_id(user_id)
    settings = get_notification_settings(user_id)
    if user_data:
        msg = (
            f"👤 Ваш профиль\n\n"
            f"🆔 VK ID: {user_data['vk_id']}\n"
            f"🌐 ID на сайте: {user_data['site_id']}\n"
            f"👤 Ник на сайте: {user_data['site_name']}\n"
            f"📅 Привязан: {user_data['linked_at']}\n\n"
        )
        msg += "🔔 Активные уведомления:\n"
        notifs = []
        if settings['notify_forecast']: notifs.append("📊 Прогнозы")
        if settings['notify_chat']: notifs.append("💬 Сообщения в командном чате")
        if settings['notify_fantasy']: notifs.append("🏑 Фэнтези")
        msg += "   ✅ " + ", ".join(notifs) + "\n" if notifs else "   ❌ Все уведомления отключены\n"

        if settings['notify_forecast']:
            msg += "\n⏰ Напоминания о матчах:\n"
            reminders = [f"{h}ч" for h, key in [(1,'notify_1h'), (2,'notify_2h'), (5,'notify_5h'), (12,'notify_12h'), (24,'notify_24h')] if settings[key]]
            msg += f"   ✅ За {', '.join(reminders)} до начала\n" if reminders else "   ❌ Отключены\n"

        if settings['notify_fantasy']:
            msg += "\n🏑 Напоминания о фэнтези (до дедлайна):\n"
            fr = [f"{h}ч" for h, key in [(1,'notify_fantasy_1h'), (2,'notify_fantasy_2h'), (3,'notify_fantasy_3h'), (6,'notify_fantasy_6h'), (12,'notify_fantasy_12h'), (24,'notify_fantasy_24h')] if settings[key]]
            msg += f"   ✅ За {', '.join(fr)}\n" if fr else "   ❌ Отключены\n"

        msg += "\n⚠️ Если вы хотите отвязать аккаунт, нажмите кнопку ниже."
    else:
        msg = "👤 Информация о профиле недоступна."
    send_message(user_id, msg, create_profile_keyboard())


def show_settings_screen(user_id):
    set_user_state(user_id, STATE_SETTINGS)
    settings = get_notification_settings(user_id)
    msg = (
        "⚙️ Настройки уведомлений\n\n"
        "Нажмите на кнопку, чтобы включить или отключить уведомление.\n\n"
        "📊 — новые прогнозы на матчи\n"
        "💬 — сообщения в командном чате\n"
        "🏑 — напоминания о фэнтези (сборка/заявка команды)"
    )
    send_message(user_id, msg, create_settings_keyboard(settings))


def show_reminders_screen(user_id):
    set_user_state(user_id, STATE_SETTINGS_REMINDERS)
    settings = get_notification_settings(user_id)
    msg = (
        "⏰ Напоминания о матчах\n\n"
        "Выберите, за сколько часов до начала матча получать напоминание.\n\n"
        "💡 Можно включить несколько вариантов одновременно!"
    )
    send_message(user_id, msg, create_settings_reminders_keyboard(settings))


def show_fantasy_reminders_screen(user_id):
    set_user_state(user_id, STATE_SETTINGS_FANTASY)
    settings = get_notification_settings(user_id)
    msg = (
        "🏑 Напоминания о фэнтези\n\n"
        "Выберите, за сколько часов до дедлайна получать напоминание "
        "о несобранной или незаявленной команде.\n\n"
        "💡 Можно включить несколько вариантов одновременно!"
    )
    send_message(user_id, msg, create_fantasy_reminders_keyboard(settings))


def main():
    logger.info("=" * 50)
    logger.info("🤖 Бот ХК Трубник запускается...")
    logger.info(f"👑 Админы: {ADMIN_IDS}")
    logger.info("=" * 50)
    init_db()
    start_scheduler()
    logger.info("⏳ Ожидание сообщений...")

    for event in longpoll.listen():
        if event.type == VkEventType.MESSAGE_NEW and event.to_me:
            user_id = event.user_id
            text = event.text.strip()
            state = get_user_state(user_id)
            text_lower = text.lower()

            # ⭐ ПРИНУДИТЕЛЬНАЯ ПРОВЕРКА ПОДПИСКИ ПРИ КАЖДОМ ВХОДЕ В МЕНЮ
            if text_lower in ['/start', 'в меню', '🏠 в меню', 'меню', 'начало', 'старт', '🏠в меню', '🔙 назад в меню', '🔙 в главное меню', 'в главное меню']:
                if is_user_linked(user_id):
                    # Пользователь привязан — ПРОВЕРЯЕМ подписку
                    if check_subscription(user_id):
                        logger.info(f"[{user_id}] Подписка подтверждена, показываем меню")
                        set_user_state(user_id, STATE_LINKED)
                        show_main_screen(user_id)
                    else:
                        # ⭐ Отписался — блокируем и просим подписаться снова
                        logger.warning(f"[{user_id}] ПОЛЬЗОВАТЕЛЬ ОТПИСАЛСЯ — блокируем доступ")
                        set_user_state(user_id, STATE_CHECK_SUB)
                        send_message(
                            user_id,
                            f"⚠️ Вы отписались от нашей группы.\n\n"
                            f"Чтобы продолжить пользоваться ботом, подпишитесь снова:\n"
                            f"{GROUP_LINK}\n\n"
                            f"После подписки нажмите кнопку ниже.",
                            create_subscription_keyboard()
                        )
                elif state in [STATE_CHECK_SUB, STATE_WAIT_CODE]:
                    show_subscription_screen(user_id) if state == STATE_CHECK_SUB else show_link_screen(user_id)
                else:
                    show_consent_screen(user_id)
                continue

            if state == STATE_CONSENT:
                if text_lower in ['да', '✅ да', 'да, согласен', '✅ да, согласен', 'согласен', 'yes']:
                    set_user_state(user_id, STATE_CHECK_SUB)
                    show_subscription_screen(user_id)
                else:
                    delete_user_data(user_id)
                    send_message(user_id, "Мы уважаем ваше решение. Ваши данные удалены.", create_consent_keyboard())
                continue

            if text_lower in ['отказаться', '❌ отказаться']:
                delete_user_data(user_id)
                send_message(user_id, "Мы удалили ваши данные.", create_consent_keyboard())
                continue

            if text_lower in ['я подписался', '✅ я подписался', 'проверить подписку']:
                state = STATE_CHECK_SUB

            if state == STATE_CHECK_SUB:
                show_subscription_screen(user_id)
            elif state == STATE_WAIT_CODE:
                user_code = text.strip()
                send_message(user_id, "⏳ Проверяю код и связываю аккаунты...")
                vk_login = get_vk_login(user_id)
                success, msg, site_id, site_name = link_account_on_site('vk', user_id, user_code)
                if success and site_id:
                    if save_linked_user(user_id, site_id, vk_login, site_name, user_code):
                        set_user_state(user_id, STATE_LINKED)
                        logger.info(f"[{user_id}] 🎉 УСПЕШНАЯ ПРИВЯЗКА: site_id={site_id}")
                        notify_admins_link(user_id, site_id, site_name)

                        # Клавиатура со ссылкой на профиль + меню
                        from config import SITE_PROFILE_URL
                        profile_url = SITE_PROFILE_URL.replace('{site_id}', str(site_id))
                        keyboard = VkKeyboard(one_time=False)
                        keyboard.add_openlink_button(label='👤 Мой профиль на сайте', link=profile_url)
                        keyboard.add_line()
                        if is_admin(user_id):
                            keyboard.add_button('⚙️ Настройки уведомлений', color=VkKeyboardColor.SECONDARY)
                            keyboard.add_line()
                            keyboard.add_button('🔗 Мой профиль', color=VkKeyboardColor.SECONDARY)
                            keyboard.add_line()
                            keyboard.add_button('📊 Статус', color=VkKeyboardColor.PRIMARY)
                            keyboard.add_button('👥 Пользователи', color=VkKeyboardColor.PRIMARY)
                        else:
                            keyboard.add_button('⚙️ Настройки уведомлений', color=VkKeyboardColor.SECONDARY)
                            keyboard.add_line()
                            keyboard.add_button('🔗 Мой профиль', color=VkKeyboardColor.SECONDARY)

                        send_message(
                            user_id,
                            f"🎉 Готово, {site_name}!\n\nВаш аккаунт успешно связан с сайтом.\n🆔 Ваш ID на сайте: {site_id}\n\nТеперь вам доступны персональные уведомления!",
                            keyboard.get_keyboard()
                        )
                    else:
                        send_message(user_id, "❌ Не удалось сохранить данные.", create_link_keyboard())
                else:
                    send_message(user_id, f"❌ Не удалось связать аккаунты. {msg}", create_link_keyboard())
            elif state == STATE_LINKED:
                if text_lower in ['⚙️ настройки уведомлений', 'настройки уведомлений', 'настройки']:
                    show_settings_screen(user_id)
                elif text_lower in ['🔗 мой профиль', 'мой профиль', 'профиль']:
                    show_profile_screen(user_id)
                elif text_lower in ['🔓 отвязать аккаунт', 'отвязать аккаунт', 'отвязать']:
                    set_user_state(user_id, STATE_UNLINK_CONFIRM)
                    send_message(user_id, "⚠️ Вы действительно хотите отвязать аккаунт от сайта?\n\nВсе ваши данные будут удалены из бота.", create_unlink_confirm_keyboard())
                elif text_lower in ['📊 статус', 'статус']:
                    if is_admin(user_id):
                        show_status_screen(user_id)
                    else:
                        show_main_screen(user_id)
                elif text_lower in ['👥 пользователи', 'пользователи']:
                    if is_admin(user_id):
                        show_users_screen(user_id)
                    else:
                        show_main_screen(user_id)
                elif text_lower in ['🔙 назад', 'назад']:
                    show_main_screen(user_id)
                else:
                    show_main_screen(user_id)
            elif state == STATE_SETTINGS:
                setting_map = {
                    '📊 прогнозы: ✅': 'notify_forecast', '📊 прогнозы: ❌': 'notify_forecast',
                    '💬 сообщения в командном чате: ✅': 'notify_chat', '💬 сообщения в командном чате: ❌': 'notify_chat',
                    '🏑 фэнтези: ✅': 'notify_fantasy', '🏑 фэнтези: ❌': 'notify_fantasy',
                }
                setting_name = setting_map.get(text_lower)
                if setting_name:
                    toggle_notification_setting(user_id, setting_name)
                    show_settings_screen(user_id)
                elif text_lower in ['⏰ напоминания о матчах →', '⏰ напоминания о матчах']:
                    if get_notification_settings(user_id)['notify_forecast']:
                        show_reminders_screen(user_id)
                    else:
                        send_message(user_id, "⚠️ Сначала включите уведомления о прогнозах.", create_settings_keyboard(get_notification_settings(user_id)))
                elif text_lower in ['🏑 напоминания о фэнтези →', '🏑 напоминания о фэнтези']:
                    if get_notification_settings(user_id)['notify_fantasy']:
                        show_fantasy_reminders_screen(user_id)
                    else:
                        send_message(user_id, "⚠️ Сначала включите уведомления о фэнтези.", create_settings_keyboard(get_notification_settings(user_id)))
                elif text_lower in ['🔙 назад в меню', 'назад в меню']:
                    set_user_state(user_id, STATE_LINKED)
                    show_main_screen(user_id)
                else:
                    show_settings_screen(user_id)
            elif state == STATE_SETTINGS_REMINDERS:
                setting_map = {
                    '🔔 за 1 час: ✅': 'notify_1h', '🔔 за 1 час: ❌': 'notify_1h',
                    '🔔 за 2 часа: ✅': 'notify_2h', '🔔 за 2 часа: ❌': 'notify_2h',
                    '🔔 за 5 часов: ✅': 'notify_5h', '🔔 за 5 часов: ❌': 'notify_5h',
                    '🔔 за 12 часов: ✅': 'notify_12h', '🔔 за 12 часов: ❌': 'notify_12h',
                    '🔔 за 24 часа: ✅': 'notify_24h', '🔔 за 24 часа: ❌': 'notify_24h',
                }
                setting_name = setting_map.get(text_lower)
                if setting_name:
                    toggle_notification_setting(user_id, setting_name)
                    show_reminders_screen(user_id)
                elif text_lower in ['🔙 к настройкам', 'к настройкам']:
                    show_settings_screen(user_id)
                else:
                    show_reminders_screen(user_id)
            elif state == STATE_SETTINGS_FANTASY:
                setting_map = {
                    '🔔 за 1 час: ✅': 'notify_fantasy_1h', '🔔 за 1 час: ❌': 'notify_fantasy_1h',
                    '🔔 за 2 часа: ✅': 'notify_fantasy_2h', '🔔 за 2 часа: ❌': 'notify_fantasy_2h',
                    '🔔 за 3 часа: ✅': 'notify_fantasy_3h', '🔔 за 3 часа: ❌': 'notify_fantasy_3h',
                    '🔔 за 6 часов: ✅': 'notify_fantasy_6h', '🔔 за 6 часов: ❌': 'notify_fantasy_6h',
                    '🔔 за 12 часов: ✅': 'notify_fantasy_12h', '🔔 за 12 часов: ❌': 'notify_fantasy_12h',
                    '🔔 за 24 часа: ✅': 'notify_fantasy_24h', '🔔 за 24 часа: ❌': 'notify_fantasy_24h',
                }
                setting_name = setting_map.get(text_lower)
                if setting_name:
                    toggle_notification_setting(user_id, setting_name)
                    show_fantasy_reminders_screen(user_id)
                elif text_lower in ['✅ готово', 'готово']:
                    show_settings_screen(user_id)
                else:
                    show_fantasy_reminders_screen(user_id)
            elif state == STATE_UNLINK_CONFIRM:
                logger.info(f"[{user_id}] === UNLINK_CONFIRM ===")
                logger.info(f"[{user_id}] Получен текст: '{text}'")
                logger.info(f"[{user_id}] Текст lower: '{text_lower}'")

                should_unlink = False
                if 'отвязать' in text_lower:
                    should_unlink = True
                    logger.info(f"[{user_id}] Распознано: содержит 'отвязать'")
                elif text_lower in ['да', '✅ да', 'yes', 'y', '1']:
                    should_unlink = True
                    logger.info(f"[{user_id}] Распознано: точное совпадение с 'да'")
                elif 'да' in text_lower and len(text_lower) <= 10:
                    should_unlink = True
                    logger.info(f"[{user_id}] Распознано: содержит 'да' (короткий текст)")

                if should_unlink:
                    logger.info(f"[{user_id}] Начинаем процедуру отвязки...")
                    user_data = get_linked_user_by_vk_id(user_id)
                    if user_data:
                        logger.info(f"[{user_id}] Данные найдены: site_id={user_data['site_id']}, site_name={user_data['site_name']}")
                    else:
                        logger.warning(f"[{user_id}] Данные пользователя НЕ найдены в БД!")

                    try:
                        delete_user_data(user_id)
                        logger.info(f"[{user_id}] ✅ Данные удалены из БД бота")
                    except Exception as e:
                        logger.error(f"[{user_id}] ❌ Ошибка удаления из БД: {e}", exc_info=True)

                    success = False
                    msg = ''
                    if user_data:
                        try:
                            success, msg, affected = unlink_account_on_site('vk', user_id)
                            logger.info(f"[{user_id}] Ответ сайта: success={success}, msg='{msg}', affected={affected}")
                            if success:
                                logger.info(f"[{user_id}] ✅ Сайт очистил vk_id (строк: {affected})")
                            else:
                                logger.error(f"[{user_id}] ❌ Сайт вернул ошибку: {msg}")
                        except Exception as e:
                            logger.error(f"[{user_id}] ❌ Исключение при вызове сайта: {e}", exc_info=True)
                            success, msg = False, str(e)

                        try:
                            notify_admins_unlink(user_id, user_data['site_id'], user_data['site_name'])
                            logger.info(f"[{user_id}] Админы уведомлены")
                        except Exception as e:
                            logger.error(f"[{user_id}] Ошибка уведомления админов: {e}")

                        if success:
                            send_message(user_id, "✅ Ваш аккаунт успешно отвязан. Все данные удалены из бота и сайта.", create_consent_keyboard())
                        else:
                            send_message(user_id, f"⚠️ Данные удалены из бота, но не удалось отвязать на сайте: {msg}", create_consent_keyboard())
                    else:
                        send_message(user_id, "❌ Не удалось найти данные вашего аккаунта.", create_consent_keyboard())
                else:
                    logger.info(f"[{user_id}] Отмена отвязки (текст не распознан как подтверждение)")
                    set_user_state(user_id, STATE_LINKED)
                    show_main_screen(user_id)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен пользователем (Ctrl+C)")
    except Exception as e:
        logger.critical(f"💥 Критическая ошибка бота: {e}", exc_info=True)
