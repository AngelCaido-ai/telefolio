'use client'

import { useEffect, useState } from 'react'

interface TelegramUser {
  id: number
  first_name: string
  last_name?: string
  username?: string
  language_code?: string
}

interface TelegramAuthData {
  user: TelegramUser
  auth_date: number
  hash: string
}

export function useTelegramAuth() {
  const [initData, setInitData] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isTelegramWebApp, setIsTelegramWebApp] = useState(false)

  useEffect(() => {
    // Проверяем, запущено ли приложение в Telegram WebApp
    if (typeof window !== 'undefined' && (window as any).Telegram?.WebApp) {
      const tg = (window as any).Telegram.WebApp
      setIsTelegramWebApp(true)
      
      // Инициализируем WebApp
      tg.ready()
      tg.expand()
      
      // Получаем данные инициализации
      const data = tg.initData
      if (data) {
        setInitData(data)
      } else {
        // Если нет данных, не показываем ошибку - это нормально для тестирования
        console.log('Telegram WebApp данные не найдены - используем тестовый режим')
      }
    } else {
      console.log('Приложение не запущено в Telegram WebApp - используем тестовый режим')
    }
    
    setIsLoading(false)
  }, [])

  const enableTelegramAuth = () => {
    if (typeof window !== 'undefined' && (window as any).Telegram?.WebApp) {
      const tg = (window as any).Telegram.WebApp
      const data = tg.initData
      if (data) {
        setInitData(data)
        setError(null)
        return true
      } else {
        setError('Не удалось получить данные авторизации Telegram')
        return false
      }
    } else {
      setError('Приложение не запущено в Telegram WebApp')
      return false
    }
  }

  return {
    initData,
    isLoading,
    error,
    isTelegramWebApp,
    enableTelegramAuth
  }
}
