# logger.py - Настройка логирования для всего проекта

import logging
import logging.handlers
from config import LOG_LEVEL, LOG_FILE

def setup_logger():
    """
    Настраивает логгер с записью в файл и выводом в консоль.
    Используется ротация: старые логи архивируются автоматически.
    """
    # Создаём главный логгер
    logger = logging.getLogger('trubnik_bot')
    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))
    
    # Очищаем существующие обработчики (на случай повторного вызова)
    if logger.handlers:
        logger.handlers.clear()
    
    # Формат сообщений
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # --- Обработчик 1: запись в файл с ротацией ---
    # Максимум 5 МБ на файл, хранится 3 старых файла
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=5*1024*1024,  # 5 МБ
        backupCount=3,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    
    # --- Обработчик 2: вывод в консоль ---
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))
    logger.addHandler(console_handler)
    
    return logger

# Создаём логгер при импорте модуля
logger = setup_logger()