# config.py - Настройки и константы бота (читаются из .env)

import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# --- VK API ---
TOKEN = os.getenv('VK_TOKEN')
GROUP_ID = os.getenv('VK_GROUP_ID', 'trubnikf')
GROUP_LINK = os.getenv('VK_GROUP_LINK', 'https://vk.ru/trubnikf')

# --- Сайт (привязка/отвязка) ---
SITE_API_URL = os.getenv('SITE_API_URL')
SITE_API_UNLINK_URL = os.getenv('SITE_API_UNLINK_URL', 'https://trubnik.info/api/unlink_bot.php')
BOT_SECRET_KEY = os.getenv('BOT_SECRET_KEY')

# --- Сайт (API для фоновых уведомлений) ---
SITE_API_MATCHES = os.getenv('SITE_API_MATCHES', 'https://trubnik.info/api/get_matches.php')
SITE_API_FORECASTS = os.getenv('SITE_API_FORECASTS', 'https://trubnik.info/api/get_forecasts.php')
SITE_API_CHAT = os.getenv('SITE_API_CHAT', 'https://trubnik.info/api/get_chat_messages.php')
SITE_API_FANTASY = os.getenv('SITE_API_FANTASY', 'https://trubnik.info/api/get_fantasy.php')
SITE_API_ANNOUNCEMENTS = os.getenv('SITE_API_ANNOUNCEMENTS', 'https://trubnik.info/api/get_announcements.php')
SITE_API_NEW_TOURNAMENTS = os.getenv('SITE_API_NEW_TOURNAMENTS', 'https://trubnik.info/api/get_new_tournaments.php')

# --- Профиль пользователя на сайте ---
SITE_PROFILE_URL = os.getenv('SITE_PROFILE_URL', 'https://trubnik.info/user/{site_id}')

# --- Админы ---
ADMIN_IDS = [int(x.strip()) for x in os.getenv('ADMIN_IDS', '').replace(';', ',').split(',') if x.strip().isdigit()]

# --- База данных ---
DB_FILE = os.getenv('DB_FILE', 'bot_database.db')

# --- Логирование ---
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', 'bot.log')

# --- Планировщик ---
SCHEDULER_INTERVAL = int(os.getenv('SCHEDULER_INTERVAL', '300'))
CHAT_INTERVAL = int(os.getenv('CHAT_INTERVAL', '120'))
FORECAST_INTERVAL = int(os.getenv('FORECAST_INTERVAL', '600'))
FANTASY_INTERVAL = int(os.getenv('FANTASY_INTERVAL', '600'))

# --- Состояния пользователей ---
STATE_CONSENT = 'CONSENT'
STATE_CHECK_SUB = 'CHECK_SUB'
STATE_WAIT_CODE = 'WAIT_CODE'
STATE_LINKED = 'LINKED'
STATE_SETTINGS = 'SETTINGS'
STATE_SETTINGS_REMINDERS = 'SETTINGS_REMINDERS'
STATE_SETTINGS_FANTASY = 'SETTINGS_FANTASY'
STATE_UNLINK_CONFIRM = 'UNLINK_CONFIRM'

# Проверка обязательных настроек при загрузке
if not TOKEN:
    raise ValueError("❌ Ошибка: VK_TOKEN не задан в файле .env")
if not SITE_API_URL:
    raise ValueError("❌ Ошибка: SITE_API_URL не задан в файле .env")
if not BOT_SECRET_KEY:
    raise ValueError("❌ Ошибка: BOT_SECRET_KEY не задан в файле .env")
