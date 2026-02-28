import os
from dataclasses import dataclass

@dataclass
class Config:
    # Telegram бот (ваши данные)
    BOT_TOKEN: str = "8556694694:AAFpfJMT_Z3msC-HIKVXZbt1onCcvJQCrDc"
    ADMIN_ID: int = 5093748782
    
    # Секретный ключ для API
    API_KEY: str = os.getenv('API_KEY', 'czn_secret_2026_secure_key')
    
    # База данных
    DATABASE_PATH: str = 'reviews.db'
    
    # URL сайта
    SITE_URL: str = "https://marat1488-bot.github.io/czn_bolshoy_kamen_2026"