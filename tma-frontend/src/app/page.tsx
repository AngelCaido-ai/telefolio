'use client'

import { useState } from 'react'
import { PortfolioOverview } from '@/components/portfolio/PortfolioOverview'
import { PortfolioTable } from '@/components/portfolio/PortfolioTable'
import { PortfolioChart } from '@/components/portfolio/PortfolioChart'
import { CloverPinAnimation } from '@/components/portfolio/CloverPinAnimation'
import { AlertsPanel } from '@/components/alerts/AlertsPanel'
import { CreateAlertModal } from '@/components/alerts/CreateAlertModal'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { Button } from '@/components/ui/Button'
import { useTelegramAuth } from '@/hooks/useTelegramAuth'
import { Bell, Plus, Settings, Download, Gift } from 'lucide-react'
import Link from 'next/link'

export default function Home() {
  const { initData, isLoading, error, isTelegramWebApp, enableTelegramAuth } = useTelegramAuth()
  const [isCreateAlertOpen, setIsCreateAlertOpen] = useState(false)

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-red-600 mb-4">Ошибка авторизации</h1>
          <p className="text-gray-600">{error}</p>
        </div>
      </div>
    )
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      {/* Декоративные элементы */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-gradient-to-br from-blue-400/20 to-purple-400/20 rounded-full blur-3xl animate-pulse-slow"></div>
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-gradient-to-br from-indigo-400/20 to-pink-400/20 rounded-full blur-3xl animate-pulse-slow" style={{animationDelay: '1s'}}></div>
      </div>
      
      <div className="relative container mx-auto px-4 py-6">
        {/* Заголовок с анимацией */}
        <div className="mb-8 animate-fade-in-up">
          <div className="text-center mb-6">
            <h1 className="text-3xl md:text-4xl font-bold gradient-text mb-3">
              🚀 Telefolio Portfolio
            </h1>
            <p className="text-lg text-gray-600 max-w-2xl mx-auto mb-4">
              Трекайте свои инвестиции в подарках
            </p>
            
            {/* Кнопка активации Telegram авторизации */}
            {isTelegramWebApp && !initData && (
              <div className="mb-4">
                <Button
                  onClick={enableTelegramAuth}
                  className="bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white px-6 py-2 rounded-lg shadow-lg hover-lift smooth-transition"
                >
                  🔐 Активировать Telegram авторизацию
                </Button>
                <p className="text-sm text-gray-500 mt-2">
                  Нажмите для подключения к вашему Telegram аккаунту если ты Артур захостил гитхаб пагес и твоя ссылка такова: https://angelcaido-ai.github.io/telefolio то можешь нажать эту кнопку и проверить что все работать должно или нет
                </p>
              </div>
            )}
            
            {initData && (
              <div className="mb-4">
                <div className="inline-flex items-center gap-2 bg-green-100 text-green-800 px-4 py-2 rounded-lg">
                  <span className="text-green-600">✅</span>
                  <span className="text-sm font-medium">Telegram авторизация активна</span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Навигационные кнопки */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Link href="/portfolio">
            <Button className="w-full h-20 flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white border-0 shadow-lg hover-lift smooth-transition">
              <div className="text-2xl">📊</div>
              <span className="text-sm font-medium">Портфель</span>
            </Button>
          </Link>
          
          <Link href="/add-position">
            <Button className="w-full h-20 flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-green-500 to-green-600 hover:from-green-600 hover:to-green-700 text-white border-0 shadow-lg hover-lift smooth-transition">
              <Plus className="h-6 w-6" />
              <span className="text-sm font-medium">Добавить</span>
            </Button>
          </Link>
          
          <Link href="/alerts">
            <Button className="w-full h-20 flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-purple-500 to-purple-600 hover:from-purple-600 hover:to-purple-700 text-white border-0 shadow-lg hover-lift smooth-transition">
              <Bell className="h-6 w-6" />
              <span className="text-sm font-medium">Алерты</span>
            </Button>
          </Link>
          
          <Link href="/settings">
            <Button className="w-full h-20 flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-gray-500 to-gray-600 hover:from-gray-600 hover:to-gray-700 text-white border-0 shadow-lg hover-lift smooth-transition">
              <Settings className="h-6 w-6" />
              <span className="text-sm font-medium">Настройки</span>
            </Button>
          </Link>
        </div>

        <div className="space-y-8">
          {/* Обзор портфеля с задержкой анимации */}
          <div className="animate-fade-in-up" style={{animationDelay: '0.2s'}}>
            <PortfolioOverview />
          </div>
          
          {/* График с задержкой анимации */}
          <div className="animate-fade-in-up" style={{animationDelay: '0.4s'}}>
            <PortfolioChart />
          </div>
          
          {/* Таблица с задержкой анимации */}
          <div className="animate-fade-in-up" style={{animationDelay: '0.6s'}}>
            <PortfolioTable />
          </div>

          {/* Секция уведомлений с анимацией */}
          <div className="animate-fade-in-up" style={{animationDelay: '0.8s'}}>
            <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-4 mb-6">
              <h2 className="text-2xl md:text-3xl font-bold gradient-text">🔔 Уведомления</h2>
              <Button 
                onClick={() => setIsCreateAlertOpen(true)} 
                className="w-full sm:w-auto hover-lift smooth-transition bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white border-0 shadow-lg"
              >
                <Bell className="h-4 w-4 mr-2 animate-bounce-gentle" />
                Создать уведомление
              </Button>
            </div>
            <AlertsPanel />
          </div>
        </div>

        <CreateAlertModal
          isOpen={isCreateAlertOpen}
          onClose={() => setIsCreateAlertOpen(false)}
        />
      </div>
    </main>
  )
}
