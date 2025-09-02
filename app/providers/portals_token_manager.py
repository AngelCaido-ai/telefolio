"""
Автоматический менеджер токенов для Portals API
"""
import asyncio
import logging
import os
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pathlib import Path

from pyrogram import Client
from pyrogram.raw.functions.messages import RequestAppWebView
from pyrogram.raw.types import InputBotAppShortName, InputUser
from urllib.parse import unquote

from config import settings

logger = logging.getLogger(__name__)


class PortalsTokenManager:
    """Автоматический менеджер токенов для Portals API"""
    
    def __init__(self):
        self.token_file = "portals_token.txt"
        self.token_info_file = "data/portals_token_info.json"
        self.api_id = settings.telegram_api_id
        self.api_hash = settings.telegram_api_hash
        
        # Создаем папку data если её нет
        os.makedirs("data", exist_ok=True)
        
        # Загружаем информацию о токене
        self.token_info = self._load_token_info()
        
        # Инициализируем клиент Telegram с существующей сессией
        self._client: Optional[Client] = None
    
    def _load_token_info(self) -> Dict[str, Any]:
        """Загружаем информацию о токене из файла"""
        try:
            if os.path.exists(self.token_info_file):
                with open(self.token_info_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Не удалось загрузить информацию о токене: {e}")
        
        return {
            "token": "",
            "created_at": "",
            "expires_at": "",
            "last_used": "",
            "usage_count": 0,
            "is_valid": False
        }
    
    def _save_token_info(self):
        """Сохраняем информацию о токене в файл"""
        try:
            with open(self.token_info_file, 'w', encoding='utf-8') as f:
                json.dump(self.token_info, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Ошибка сохранения информации о токене: {e}")
    
    def _save_token_to_file(self, token: str):
        """Сохраняем токен в файл portals_token.txt"""
        try:
            with open(self.token_file, 'w', encoding='utf-8') as f:
                f.write(token)
            logger.info("Токен сохранен в файл portals_token.txt")
        except Exception as e:
            logger.error(f"Ошибка сохранения токена в файл: {e}")
    
    def _update_env_file(self, token: str):
        """Обновляем токен в .env файле"""
        try:
            env_file = ".env"
            if os.path.exists(env_file):
                # Читаем содержимое файла
                with open(env_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                # Ищем строку с PORTALS_AUTH_TOKEN
                token_updated = False
                for i, line in enumerate(lines):
                    if line.startswith("PORTALS_AUTH_TOKEN="):
                        lines[i] = f"PORTALS_AUTH_TOKEN={token}\n"
                        token_updated = True
                        break
                
                # Если строка не найдена, добавляем её
                if not token_updated:
                    lines.append(f"PORTALS_AUTH_TOKEN={token}\n")
                
                # Записываем обновленный файл
                with open(env_file, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                logger.info("Токен обновлен в .env файле")
            else:
                logger.warning(".env файл не найден, создаем новый")
                with open(env_file, 'w', encoding='utf-8') as f:
                    f.write(f"PORTALS_AUTH_TOKEN={token}\n")
                logger.info("Создан .env файл с токеном")
                
        except Exception as e:
            logger.error(f"Ошибка обновления .env файла: {e}")
    
    def get_current_token(self) -> Optional[str]:
        """Получаем текущий токен"""
        # Сначала пробуем из файла
        if os.path.exists(self.token_file):
            try:
                with open(self.token_file, 'r', encoding='utf-8') as f:
                    token = f.read().strip()
                if token and len(token) > 100:  # Проверяем минимальную длину
                    return token
            except Exception as e:
                logger.warning(f"Ошибка чтения токена из файла: {e}")
        
        # Пробуем из переменных окружения
        env_token = os.getenv("PORTALS_AUTH_TOKEN")
        if env_token and len(env_token) > 100:
            return env_token
        
        return None
    
    def is_token_valid(self, token: str) -> bool:
        """Проверяем валидность токена"""
        if not token or len(token) < 100:
            return False
        
        # Проверяем формат токена
        if not token.startswith("tma "):
            return False
        
        # Проверяем время жизни токена
        if self.token_info.get("expires_at"):
            try:
                expires_at = datetime.fromisoformat(self.token_info["expires_at"])
                if datetime.now() > expires_at:
                    logger.info("Токен истек по времени")
                    return False
            except Exception as e:
                logger.warning(f"Ошибка проверки времени токена: {e}")
        
        return True
    
    def is_token_expiring_soon(self, hours: int = 2) -> bool:
        """Проверяем, истекает ли токен скоро"""
        if not self.token_info.get("expires_at"):
            return True  # Если нет информации о времени, считаем что истекает
        
        try:
            expires_at = datetime.fromisoformat(self.token_info["expires_at"])
            warning_time = datetime.now() + timedelta(hours=hours)
            return expires_at <= warning_time
        except Exception as e:
            logger.warning(f"Ошибка проверки времени истечения токена: {e}")
            return True
    
    async def refresh_token(self, force: bool = False) -> str:
        """Обновляем токен авторизации"""
        current_token = self.get_current_token()
        
        # Проверяем, нужен ли новый токен
        if not force and current_token and self.is_token_valid(current_token):
            if not self.is_token_expiring_soon():
                logger.info("Текущий токен валиден и не истекает скоро")
                return current_token
            else:
                logger.info("Токен истекает скоро, обновляем...")
        
        logger.info("Получаем новый токен авторизации для Portals API")
        
        try:
            # Получаем новый токен
            new_token = await self._get_fresh_token()
            
            # Обновляем информацию о токене
            now = datetime.now()
            self.token_info.update({
                "token": new_token,
                "created_at": now.isoformat(),
                "expires_at": (now + timedelta(hours=23)).isoformat(),  # 23 часа для безопасности
                "last_used": now.isoformat(),
                "usage_count": 0,
                "is_valid": True
            })
            
            # Сохраняем токен в файлы
            self._save_token_to_file(new_token)
            self._update_env_file(new_token)
            self._save_token_info()
            
            # Обновляем переменную окружения
            os.environ["PORTALS_AUTH_TOKEN"] = new_token
            
            logger.info("✅ Токен успешно обновлен и сохранен")
            return new_token
            
        except Exception as e:
            logger.error(f"❌ Ошибка обновления токена: {e}")
            raise
    
    async def _get_fresh_token(self) -> str:
        """Получаем свежий токен через Telegram API"""
        if not self._client:
            # Используем существующую сессию telefolio_auth.session
            session_file = "telefolio_auth.session"
            if os.path.exists(session_file):
                logger.info("🔑 Используем существующую сессию Telegram")
                self._client = Client(
                    'telefolio_auth', 
                    api_id=self.api_id, 
                    api_hash=self.api_hash,
                    workdir='./'  # Используем текущую директорию
                )
            else:
                logger.warning("⚠️ Сессия не найдена, создаем новую")
                # Создаем клиент с временной директорией
                import tempfile
                temp_dir = tempfile.mkdtemp()
                self._client = Client(
                    'portals_auth', 
                    api_id=self.api_id, 
                    api_hash=self.api_hash, 
                    workdir=temp_dir,
                    in_memory=True
                )
        
        try:
            async with self._client:
                logger.info("🔐 Авторизация в Telegram...")
                
                # Получаем информацию о боте Portals
                bot_entity = await self._client.get_users('portals')
                peer = await self._client.resolve_peer('portals')
                bot = InputUser(user_id=bot_entity.id, access_hash=peer.access_hash)
                
                # Создаем приложение для веб-вью
                bot_app = InputBotAppShortName(bot_id=bot, short_name='market')
                
                # Запрашиваем веб-вью
                logger.info("🌐 Запрашиваем веб-вью от бота Portals...")
                web_view = await self._client.invoke(
                    RequestAppWebView(
                        peer=peer,
                        app=bot_app,
                        platform="android",
                    )
                )
                
                # Извлекаем токен из URL
                if 'tgWebAppData=' not in web_view.url:
                    raise ValueError("Не удалось найти tgWebAppData в URL веб-вью")
                
                init_data = unquote(
                    web_view.url.split('tgWebAppData=', 1)[1].split('&tgWebAppVersion', 1)[0]
                )
                
                token = f'tma {init_data}'
                logger.info("🎉 Токен успешно получен через Telegram API")
                return token
                
        except Exception as e:
            logger.error(f"Ошибка при получении токена через Telegram API: {e}")
            raise
    
    def mark_token_used(self):
        """Отмечаем использование токена"""
        if self.token_info.get("token"):
            self.token_info["last_used"] = datetime.now().isoformat()
            self.token_info["usage_count"] = self.token_info.get("usage_count", 0) + 1
            self._save_token_info()
    
    def get_token_status(self) -> Dict[str, Any]:
        """Получаем статус токена"""
        current_token = self.get_current_token()
        
        status = {
            "has_token": bool(current_token),
            "token_length": len(current_token) if current_token else 0,
            "is_valid": self.is_token_valid(current_token) if current_token else False,
            "expires_soon": self.is_token_expiring_soon() if current_token else False,
            "info": self.token_info.copy()
        }
        
        return status
    
    async def close(self):
        """Закрываем клиент Telegram"""
        if self._client:
            await self._client.stop()
            self._client = None
    
    def cleanup(self):
        """Очищаем временные файлы"""
        try:
            if os.path.exists(self.token_file):
                os.remove(self.token_file)
                logger.info("Временный файл токена удален")
        except Exception as e:
            logger.warning(f"Не удалось удалить временный файл токена: {e}")


# Глобальный экземпляр менеджера токенов
_token_manager: Optional[PortalsTokenManager] = None


def get_token_manager() -> PortalsTokenManager:
    """Получаем глобальный экземпляр менеджера токенов"""
    global _token_manager
    
    if _token_manager is None:
        _token_manager = PortalsTokenManager()
    
    return _token_manager


async def cleanup_token_manager():
    """Очищаем ресурсы менеджера токенов"""
    global _token_manager
    
    if _token_manager:
        await _token_manager.close()
        _token_manager = None
