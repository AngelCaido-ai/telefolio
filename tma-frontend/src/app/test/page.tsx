'use client'

import { useTelegramAuth } from '@/hooks/useTelegramAuth'

export default function TestPage() {
  const { initData, isLoading, error } = useTelegramAuth()

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-100">
      <div className="bg-white p-8 rounded-lg shadow-lg max-w-md w-full">
        <h1 className="text-2xl font-bold mb-4">Тест авторизации</h1>
        
        {isLoading && (
          <div className="text-blue-600">Загрузка...</div>
        )}
        
        {error && (
          <div className="text-red-600">
            <strong>Ошибка:</strong> {error}
          </div>
        )}
        
        {initData && !error && (
          <div className="text-green-600">
            <strong>Успех!</strong> initData получен: {initData}
          </div>
        )}
        
        <div className="mt-4 text-sm text-gray-600">
          <p>isLoading: {isLoading.toString()}</p>
          <p>error: {error || 'null'}</p>
          <p>initData: {initData || 'null'}</p>
        </div>
      </div>
    </div>
  )
}
