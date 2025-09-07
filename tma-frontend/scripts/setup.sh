#!/bin/bash

# Скрипт для настройки TMA приложения

echo "🚀 Настройка Telefolio TMA Frontend..."

# Проверяем наличие Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js не найден. Установите Node.js 18+ и попробуйте снова."
    exit 1
fi

# Проверяем версию Node.js
NODE_VERSION=$(node -v | cut -d'v' -f2 | cut -d'.' -f1)
if [ "$NODE_VERSION" -lt 18 ]; then
    echo "❌ Требуется Node.js версии 18 или выше. Текущая версия: $(node -v)"
    exit 1
fi

echo "✅ Node.js версия: $(node -v)"

# Устанавливаем зависимости
echo "📦 Установка зависимостей..."
npm install

# Создаем .env.local если не существует
if [ ! -f .env.local ]; then
    echo "📝 Создание .env.local..."
    cp env.example .env.local
    echo "✅ Файл .env.local создан. Отредактируйте его при необходимости."
fi

echo "🎉 Настройка завершена!"
echo ""
echo "Для запуска в режиме разработки:"
echo "  npm run dev"
echo ""
echo "Для сборки:"
echo "  npm run build"
echo "  npm start"
