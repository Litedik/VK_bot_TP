# database.py - Работа с базой данных SQLite

import sqlite3
from datetime import datetime
from config import DB_FILE, STATE_CONSENT
from logger import logger


def init_db():
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS user_states (user_id INTEGER PRIMARY KEY, state TEXT NOT NULL DEFAULT 'CONSENT', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS linked_users (vk_id INTEGER PRIMARY KEY, site_id INTEGER, vk_login TEXT, site_name TEXT, unique_code TEXT UNIQUE, linked_at TEXT NOT NULL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS notification_settings (vk_id INTEGER PRIMARY KEY, notify_forecast INTEGER DEFAULT 1, notify_chat INTEGER DEFAULT 1, notify_fantasy INTEGER DEFAULT 1, notify_announcements INTEGER DEFAULT 1, notify_1h INTEGER DEFAULT 0, notify_2h INTEGER DEFAULT 0, notify_5h INTEGER DEFAULT 0, notify_12h INTEGER DEFAULT 0, notify_24h INTEGER DEFAULT 1, notify_new_tournaments INTEGER DEFAULT 1, updated_at TEXT NOT NULL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS notification_history (id INTEGER PRIMARY KEY AUTOINCREMENT, vk_id INTEGER NOT NULL, notification_type TEXT NOT NULL, event_id TEXT NOT NULL, sent_at TEXT NOT NULL)''')
    
    # ⭐ ДОБАВЛЕНЫ КОЛОНКИ ДЛЯ ФЭНТЕЗИ-НАПОМИНАНИЙ
    fantasy_columns = [
        'notify_fantasy_1h', 'notify_fantasy_2h', 'notify_fantasy_3h',
        'notify_fantasy_6h', 'notify_fantasy_12h', 'notify_fantasy_24h'
    ]
    for col in fantasy_columns:
        try:
            cursor.execute(f"ALTER TABLE notification_settings ADD COLUMN {col} INTEGER DEFAULT 1;")
        except sqlite3.OperationalError:
            pass  # Колонка уже существует
    
    try:
        cursor.execute("ALTER TABLE notification_settings ADD COLUMN notify_new_tournaments INTEGER DEFAULT 1;")
    except sqlite3.OperationalError:
        pass
    
    conn.commit()
    conn.close()
    logger.info(f"✅ База данных {DB_FILE} инициализирована")


def get_user_state(user_id):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT state FROM user_states WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        return result[0] if result else STATE_CONSENT
    finally:
        conn.close()


def set_user_state(user_id, state):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        cursor.execute('SELECT user_id FROM user_states WHERE user_id = ?', (user_id,))
        if cursor.fetchone():
            cursor.execute('UPDATE user_states SET state = ?, updated_at = ? WHERE user_id = ?', (state, now, user_id))
        else:
            cursor.execute('INSERT INTO user_states (user_id, state, created_at, updated_at) VALUES (?, ?, ?, ?)', (user_id, state, now, now))
        conn.commit()
    finally:
        conn.close()


def delete_user_data(vk_id):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM user_states WHERE user_id = ?', (vk_id,))
        cursor.execute('DELETE FROM linked_users WHERE vk_id = ?', (vk_id,))
        cursor.execute('DELETE FROM notification_settings WHERE vk_id = ?', (vk_id,))
        cursor.execute('DELETE FROM notification_history WHERE vk_id = ?', (vk_id,))
        conn.commit()
        logger.info(f"[{vk_id}] Все данные пользователя удалены из БД")
    finally:
        conn.close()


def save_linked_user(vk_id, site_id, vk_login, site_name, unique_code):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        cursor.execute('INSERT OR REPLACE INTO linked_users (vk_id, site_id, vk_login, site_name, unique_code, linked_at) VALUES (?, ?, ?, ?, ?, ?)', (vk_id, site_id, vk_login, site_name, unique_code, now))
        conn.commit()
        logger.info(f"[{vk_id}] Пользователь сохранен: site_id={site_id}, site_name={site_name}")
        return True
    except Exception as e:
        logger.error(f"[{vk_id}] Ошибка сохранения: {e}")
        return False
    finally:
        conn.close()


def get_linked_user_by_vk_id(vk_id):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT * FROM linked_users WHERE vk_id = ?', (vk_id,))
        result = cursor.fetchone()
        if result:
            return {'vk_id': result[0], 'site_id': result[1], 'vk_login': result[2], 'site_name': result[3], 'unique_code': result[4], 'linked_at': result[5]}
        return None
    finally:
        conn.close()


def is_user_linked(vk_id):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT vk_id FROM linked_users WHERE vk_id = ?', (vk_id,))
        return cursor.fetchone() is not None
    finally:
        conn.close()


def get_all_linked_users():
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT vk_id, site_id, site_name FROM linked_users')
        results = cursor.fetchall()
        return [{'vk_id': r[0], 'site_id': r[1], 'site_name': r[2]} for r in results]
    finally:
        conn.close()


def get_notification_settings(vk_id):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT * FROM notification_settings WHERE vk_id = ?', (vk_id,))
        result = cursor.fetchone()
        if result:
            row_dict = dict(result)
            return {
                'vk_id': row_dict['vk_id'],
                'notify_forecast': bool(row_dict.get('notify_forecast', 1)),
                'notify_chat': bool(row_dict.get('notify_chat', 1)),
                'notify_fantasy': bool(row_dict.get('notify_fantasy', 1)),
                'notify_announcements': bool(row_dict.get('notify_announcements', 1)),
                'notify_1h': bool(row_dict.get('notify_1h', 0)),
                'notify_2h': bool(row_dict.get('notify_2h', 0)),
                'notify_5h': bool(row_dict.get('notify_5h', 0)),
                'notify_12h': bool(row_dict.get('notify_12h', 0)),
                'notify_24h': bool(row_dict.get('notify_24h', 1)),
                'notify_new_tournaments': bool(row_dict.get('notify_new_tournaments', 1)),
                # ⭐ НОВЫЕ ПОЛЯ ДЛЯ ФЭНТЕЗИ-НАПОМИНАНИЙ
                'notify_fantasy_1h': bool(row_dict.get('notify_fantasy_1h', 1)),
                'notify_fantasy_2h': bool(row_dict.get('notify_fantasy_2h', 1)),
                'notify_fantasy_3h': bool(row_dict.get('notify_fantasy_3h', 1)),
                'notify_fantasy_6h': bool(row_dict.get('notify_fantasy_6h', 1)),
                'notify_fantasy_12h': bool(row_dict.get('notify_fantasy_12h', 1)),
                'notify_fantasy_24h': bool(row_dict.get('notify_fantasy_24h', 1)),
            }
        return {
            'vk_id': vk_id, 'notify_forecast': True, 'notify_chat': True, 'notify_fantasy': True,
            'notify_announcements': True, 'notify_1h': False, 'notify_2h': False, 'notify_5h': False,
            'notify_12h': False, 'notify_24h': True, 'notify_new_tournaments': True,
            # ⭐ ДЕФОЛТНЫЕ ЗНАЧЕНИЯ ДЛЯ ФЭНТЕЗИ-НАПОМИНАНИЙ
            'notify_fantasy_1h': True, 'notify_fantasy_2h': True, 'notify_fantasy_3h': True,
            'notify_fantasy_6h': True, 'notify_fantasy_12h': True, 'notify_fantasy_24h': True,
        }
    finally:
        conn.close()


def toggle_notification_setting(vk_id, setting_name):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    allowed_settings = [
        'notify_forecast', 'notify_chat', 'notify_fantasy', 'notify_announcements',
        'notify_1h', 'notify_2h', 'notify_5h', 'notify_12h', 'notify_24h',
        'notify_new_tournaments',
        # ⭐ НОВЫЕ ПОЛЯ
        'notify_fantasy_1h', 'notify_fantasy_2h', 'notify_fantasy_3h',
        'notify_fantasy_6h', 'notify_fantasy_12h', 'notify_fantasy_24h'
    ]
    if setting_name not in allowed_settings:
        conn.close()
        return False
    try:
        current_settings = get_notification_settings(vk_id)
        current_value = current_settings.get(setting_name, True)
        new_value = 0 if current_value else 1
        
        cursor.execute('SELECT vk_id FROM notification_settings WHERE vk_id = ?', (vk_id,))
        if cursor.fetchone():
            cursor.execute(f'UPDATE notification_settings SET {setting_name} = ?, updated_at = ? WHERE vk_id = ?', (new_value, now, vk_id))
        else:
            defaults = {
                'notify_forecast': 1, 'notify_chat': 1, 'notify_fantasy': 1, 'notify_announcements': 1,
                'notify_1h': 0, 'notify_2h': 0, 'notify_5h': 0, 'notify_12h': 0, 'notify_24h': 1,
                'notify_new_tournaments': 1,
                # ⭐ ДЕФОЛТНЫЕ ЗНАЧЕНИЯ ДЛЯ ФЭНТЕЗИ
                'notify_fantasy_1h': 1, 'notify_fantasy_2h': 1, 'notify_fantasy_3h': 1,
                'notify_fantasy_6h': 1, 'notify_fantasy_12h': 1, 'notify_fantasy_24h': 1
            }
            defaults[setting_name] = new_value
            cursor.execute('''INSERT INTO notification_settings 
                (vk_id, notify_forecast, notify_chat, notify_fantasy, notify_announcements,
                 notify_1h, notify_2h, notify_5h, notify_12h, notify_24h, notify_new_tournaments,
                 notify_fantasy_1h, notify_fantasy_2h, notify_fantasy_3h, notify_fantasy_6h,
                 notify_fantasy_12h, notify_fantasy_24h, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                (vk_id, defaults['notify_forecast'], defaults['notify_chat'], defaults['notify_fantasy'],
                 defaults['notify_announcements'], defaults['notify_1h'], defaults['notify_2h'],
                 defaults['notify_5h'], defaults['notify_12h'], defaults['notify_24h'],
                 defaults['notify_new_tournaments'], defaults['notify_fantasy_1h'],
                 defaults['notify_fantasy_2h'], defaults['notify_fantasy_3h'],
                 defaults['notify_fantasy_6h'], defaults['notify_fantasy_12h'],
                 defaults['notify_fantasy_24h'], now))
        conn.commit()
        logger.info(f"[{vk_id}] Настройка {setting_name} переключена на {new_value}")
        return True
    except Exception as e:
        logger.error(f"[{vk_id}] Ошибка переключения настройки: {e}")
        return False
    finally:
        conn.close()


def is_notification_sent(vk_id, notification_type, event_id):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT id FROM notification_history WHERE vk_id = ? AND notification_type = ? AND event_id = ?', (vk_id, notification_type, str(event_id)))
        return cursor.fetchone() is not None
    finally:
        conn.close()


def mark_notification_sent(vk_id, notification_type, event_id):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        cursor.execute('INSERT OR IGNORE INTO notification_history (vk_id, notification_type, event_id, sent_at) VALUES (?, ?, ?, ?)', (vk_id, notification_type, str(event_id), now))
        conn.commit()
    except Exception as e:
        logger.error(f"Ошибка записи истории: {e}")
    finally:
        conn.close()


def cleanup_old_history(days=30):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM notification_history WHERE sent_at < datetime('now', ?)", (f'-{days} days',))
        conn.commit()
        logger.info(f"Очищена старая история уведомлений (старше {days} дней)")
    finally:
        conn.close()
        
# ============================================
# ⭐ ФУНКЦИИ ДЛЯ АДМИН-ПАНЕЛИ
# ============================================

def get_linked_users_count():
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT COUNT(*) FROM linked_users')
        return cursor.fetchone()[0]
    finally:
        conn.close()


def get_recent_linked_users(limit=5):
    conn = sqlite3.connect(DB_FILE, timeout=20)
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT vk_id, site_id, site_name, linked_at FROM linked_users ORDER BY linked_at DESC LIMIT ?', (limit,))
        return [{'vk_id': r[0], 'site_id': r[1], 'site_name': r[2], 'linked_at': r[3]} for r in cursor.fetchall()]
    finally:
        conn.close()
