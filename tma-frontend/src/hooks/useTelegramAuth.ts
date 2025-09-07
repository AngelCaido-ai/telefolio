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

  useEffect(() => {
    // ВРЕМЕННО ОТКЛЮЧЕНО ДЛЯ ТЕСТИРОВАНИЯ
    // Возвращаем тестовые данные
    setInitData('test_init_data')
    setIsLoading(false)
    
    // Оригинальный код (закомментирован):
    // try {
    //   // Проверяем, что мы в Telegram WebApp
    //   if (typeof window !== 'undefined' && window.Telegram?.WebApp) {
    //     const webApp = window.Telegram.WebApp
    //     webApp.ready()
    //     
    //     // Получаем initData для авторизации
    //     const data = webApp.initData
    //     if (data) {
    //       setInitData(data)
    //     } else {
    //       setError('Не удалось получить данные авторизации Telegram')
    //     }
    //   } else {
    //     setError('Приложение должно запускаться в Telegram')
    //   }
    // } catch (err) {
    //   setError('Ошибка инициализации Telegram WebApp')
    //   console.error('Telegram WebApp error:', err)
    // } finally {
    //   setIsLoading(false)
    // }
  }, [])

  return { initData, isLoading, error }
}
