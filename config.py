"""
Конфигурация приложения Telefolio
"""
import os
from typing import Optional


# Загружаем переменные окружения из .env файла
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv не установлен, используем системные переменные


class Settings:
    """Настройки приложения"""
    
    def __init__(self):
        # Telegram Bot
        self.bot_token = os.getenv("BOT_TOKEN", "your_telegram_bot_token_here")
        
        # Database
        self.database_url = os.getenv("DATABASE_URL", "postgresql://telefolio:password@localhost:5432/telefolio_db")
        self.alembic_database_url = os.getenv("ALEMBIC_DATABASE_URL", "postgresql://telefolio:password@localhost:5432/telefolio_db")
        
        # Redis
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        
        # API Settings
        self.api_host = os.getenv("API_HOST", "0.0.0.0")
        self.api_port = int(os.getenv("API_PORT", "8000"))
        self.api_secret_key = os.getenv("API_SECRET_KEY", "your_secret_key_here_change_in_production")
        
        # Logging
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        
        # Currency API Configuration
        self.currency_api_key = os.getenv("CURRENCY_API_KEY")
        
        # Telegram Stars Provider Configuration
        self.stars_reference_price = float(os.getenv("STARS_REFERENCE_PRICE", "1.0"))
        
        # Telegram API Configuration (для Portals API)
        self.telegram_api_id = int(os.getenv("TELEGRAM_API_ID", "0"))
        self.telegram_api_hash = os.getenv("TELEGRAM_API_HASH", "")
        self.portals_auth_token = os.getenv("PORTALS_AUTH_TOKEN", "")
        
        # Alert Configuration
        self.alert_check_interval = int(os.getenv("ALERT_CHECK_INTERVAL", "300"))
        
        # Price Update Configuration
        self.price_update_interval = int(os.getenv("PRICE_UPDATE_INTERVAL", "600"))
        
        # Report Configuration
        self.report_export_path = os.getenv("REPORT_EXPORT_PATH", "./exports")
        self.report_retention_days = int(os.getenv("REPORT_RETENTION_DAYS", "30"))
        
        # Development Configuration
        self.debug = os.getenv("DEBUG", "true").lower() == "true"
        self.environment = os.getenv("ENVIRONMENT", "development")
        
        # Legacy settings (для обратной совместимости)
        self.secret_key = self.api_secret_key
        self.ton_api_key = os.getenv("TON_API_KEY")
        self.default_base_currency = "EUR"

        self.price_cache_ttl = 900  # 15 минут
        self.alert_cooldown = 3600  # 1 час

        # --- DB Pool & Concurrency tuning ---
        self.db_pool_size = int(os.getenv("DB_POOL_SIZE", "20"))
        self.db_max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "40"))
        self.db_pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "60"))
        self.db_pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "300"))
        self.db_max_concurrency = int(os.getenv("DB_MAX_CONCURRENCY", "20"))


settings = Settings()
