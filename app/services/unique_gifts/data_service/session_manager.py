"""
Менеджер сессий для Telegram userbot
"""
import os
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class SessionManager:
    """
    Менеджер для безопасного хранения и управления Telegram сессиями
    
    Функции:
    - Шифрование файлов сессий
    - Ротация ключей шифрования
    - Hot-reload сессий
    - Резервное копирование
    """
    
    def __init__(
        self,
        session_file: Optional[str] = None,
        encryption_key: Optional[str] = None,
        backup_sessions: bool = True
    ):
        self.session_file = session_file or "gifts_userbot.session"
        self.backup_sessions = backup_sessions
        
        # Настройка шифрования
        self.encryption_key = encryption_key or os.getenv("SESSION_ENCRYPTION_KEY")
        if self.encryption_key:
            self.cipher = Fernet(self.encryption_key.encode())
        else:
            self.cipher = None
            logger.warning("No encryption key provided - sessions will not be encrypted")
        
        # Метаданные сессии
        self.session_metadata: Dict[str, Any] = {}
        self.metadata_file = f"{self.session_file}.meta"
        
        self._load_session_metadata()
    
    def get_session_file(self) -> str:
        """Получить путь к файлу сессии"""
        return self.session_file
    
    def _load_session_metadata(self):
        """Загрузить метаданные сессии"""
        try:
            if os.path.exists(self.metadata_file):
                with open(self.metadata_file, 'r') as f:
                    self.session_metadata = json.load(f)
            else:
                self.session_metadata = {
                    "created_at": datetime.now().isoformat(),
                    "last_accessed": None,
                    "access_count": 0,
                    "encrypted": bool(self.cipher)
                }
                self._save_session_metadata()
        except Exception as e:
            logger.warning(f"Failed to load session metadata: {e}")
            self.session_metadata = {}
    
    def _save_session_metadata(self):
        """Сохранить метаданные сессии"""
        try:
            self.session_metadata["last_accessed"] = datetime.now().isoformat()
            self.session_metadata["access_count"] = self.session_metadata.get("access_count", 0) + 1
            
            with open(self.metadata_file, 'w') as f:
                json.dump(self.session_metadata, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save session metadata: {e}")
    
    def encrypt_session_file(self) -> bool:
        """
        Зашифровать существующий файл сессии
        
        Returns:
            True если шифрование прошло успешно
        """
        if not self.cipher:
            logger.warning("No encryption key available")
            return False
        
        try:
            session_path = Path(self.session_file)
            if not session_path.exists():
                logger.info("Session file does not exist yet")
                return True
            
            # Читаем оригинальный файл
            with open(session_path, 'rb') as f:
                original_data = f.read()
            
            # Создаем резервную копию
            if self.backup_sessions:
                backup_path = f"{self.session_file}.backup"
                with open(backup_path, 'wb') as f:
                    f.write(original_data)
                logger.info(f"Session backup created: {backup_path}")
            
            # Шифруем данные
            encrypted_data = self.cipher.encrypt(original_data)
            
            # Записываем зашифрованные данные
            with open(session_path, 'wb') as f:
                f.write(encrypted_data)
            
            # Обновляем метаданные
            self.session_metadata["encrypted"] = True
            self.session_metadata["encrypted_at"] = datetime.now().isoformat()
            self._save_session_metadata()
            
            logger.info("Session file encrypted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to encrypt session file: {e}")
            return False
    
    def decrypt_session_file(self) -> bool:
        """
        Расшифровать файл сессии
        
        Returns:
            True если расшифровка прошла успешно
        """
        if not self.cipher:
            logger.warning("No encryption key available")
            return False
        
        try:
            session_path = Path(self.session_file)
            if not session_path.exists():
                logger.info("Session file does not exist")
                return True
            
            # Читаем зашифрованный файл
            with open(session_path, 'rb') as f:
                encrypted_data = f.read()
            
            # Расшифровываем данные
            try:
                decrypted_data = self.cipher.decrypt(encrypted_data)
            except Exception:
                # Возможно файл уже расшифрован
                logger.info("Session file appears to be unencrypted")
                return True
            
            # Записываем расшифрованные данные
            with open(session_path, 'wb') as f:
                f.write(decrypted_data)
            
            logger.info("Session file decrypted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to decrypt session file: {e}")
            return False
    
    def validate_session(self) -> bool:
        """
        Проверить валидность сессии
        
        Returns:
            True если сессия валидна
        """
        try:
            session_path = Path(self.session_file)
            
            if not session_path.exists():
                logger.info("Session file does not exist")
                return False
            
            # Проверяем размер файла
            file_size = session_path.stat().st_size
            if file_size == 0:
                logger.warning("Session file is empty")
                return False
            
            # Если файл зашифрован, проверяем возможность расшифровки
            if self.session_metadata.get("encrypted", False) and self.cipher:
                with open(session_path, 'rb') as f:
                    encrypted_data = f.read()
                
                try:
                    self.cipher.decrypt(encrypted_data)
                    logger.info("Encrypted session validation successful")
                except Exception as e:
                    logger.error(f"Failed to decrypt session for validation: {e}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Session validation failed: {e}")
            return False
    
    def create_backup(self) -> Optional[str]:
        """
        Создать резервную копию сессии
        
        Returns:
            Путь к резервной копии или None при ошибке
        """
        try:
            session_path = Path(self.session_file)
            if not session_path.exists():
                logger.info("No session file to backup")
                return None
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"{self.session_file}.backup.{timestamp}"
            
            # Копируем файл
            with open(session_path, 'rb') as src, open(backup_path, 'wb') as dst:
                dst.write(src.read())
            
            # Копируем метаданные
            meta_backup_path = f"{self.metadata_file}.backup.{timestamp}"
            if os.path.exists(self.metadata_file):
                with open(self.metadata_file, 'r') as src, open(meta_backup_path, 'w') as dst:
                    dst.write(src.read())
            
            logger.info(f"Session backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Failed to create session backup: {e}")
            return None
    
    def restore_backup(self, backup_path: str) -> bool:
        """
        Восстановить сессию из резервной копии
        
        Args:
            backup_path: Путь к резервной копии
            
        Returns:
            True если восстановление прошло успешно
        """
        try:
            backup_file = Path(backup_path)
            if not backup_file.exists():
                logger.error(f"Backup file not found: {backup_path}")
                return False
            
            # Создаем текущую резервную копию перед восстановлением
            current_backup = self.create_backup()
            if current_backup:
                logger.info(f"Current session backed up to: {current_backup}")
            
            # Восстанавливаем сессию
            with open(backup_path, 'rb') as src, open(self.session_file, 'wb') as dst:
                dst.write(src.read())
            
            # Восстанавливаем метаданные если есть
            meta_backup_path = backup_path.replace('.session.backup', '.session.meta.backup')
            if os.path.exists(meta_backup_path):
                with open(meta_backup_path, 'r') as src, open(self.metadata_file, 'w') as dst:
                    dst.write(src.read())
                self._load_session_metadata()
            
            logger.info(f"Session restored from backup: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to restore session backup: {e}")
            return False
    
    def cleanup_old_backups(self, keep_count: int = 5):
        """
        Очистить старые резервные копии
        
        Args:
            keep_count: Количество резервных копий для сохранения
        """
        try:
            session_dir = Path(self.session_file).parent
            backup_pattern = f"{Path(self.session_file).name}.backup.*"
            
            # Находим все резервные копии
            backup_files = list(session_dir.glob(backup_pattern))
            backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            # Удаляем старые копии
            for backup_file in backup_files[keep_count:]:
                try:
                    backup_file.unlink()
                    logger.info(f"Removed old backup: {backup_file}")
                except Exception as e:
                    logger.warning(f"Failed to remove backup {backup_file}: {e}")
            
            # Очищаем метаданные
            meta_backup_pattern = f"{Path(self.metadata_file).name}.backup.*"
            meta_backup_files = list(session_dir.glob(meta_backup_pattern))
            meta_backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            for meta_backup_file in meta_backup_files[keep_count:]:
                try:
                    meta_backup_file.unlink()
                except Exception as e:
                    logger.warning(f"Failed to remove meta backup {meta_backup_file}: {e}")
            
        except Exception as e:
            logger.error(f"Failed to cleanup old backups: {e}")
    
    def get_session_info(self) -> Dict[str, Any]:
        """Получить информацию о сессии"""
        session_path = Path(self.session_file)
        
        info = {
            "session_file": self.session_file,
            "exists": session_path.exists(),
            "size": session_path.stat().st_size if session_path.exists() else 0,
            "encrypted": self.session_metadata.get("encrypted", False),
            "created_at": self.session_metadata.get("created_at"),
            "last_accessed": self.session_metadata.get("last_accessed"),
            "access_count": self.session_metadata.get("access_count", 0)
        }
        
        if session_path.exists():
            stat = session_path.stat()
            info.update({
                "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "size_mb": round(stat.st_size / 1024 / 1024, 2)
            })
        
        return info
    
    async def close(self):
        """Закрыть менеджер сессий"""
        try:
            # Сохраняем метаданные
            self._save_session_metadata()
            
            # Очищаем старые резервные копии
            if self.backup_sessions:
                self.cleanup_old_backups()
            
            logger.info("Session manager closed")
            
        except Exception as e:
            logger.warning(f"Error closing session manager: {e}")
