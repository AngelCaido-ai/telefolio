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
import { Bell, Gift } from 'lucide-react'
import Link from 'next/link'

export default function Home() {
  const { initData, isLoading, error } = useTelegramAuth()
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
            <p className="text-lg text-gray-600 max-w-2xl mx-auto">
              Трекайте свои инвестиции в подарках
            </p>
          </div>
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
          
          {/* Секция подарков с анимацией */}
          <div className="animate-fade-in-up" style={{animationDelay: '0.8s'}}>
            <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-4 mb-6">
              <h2 className="text-2xl md:text-3xl font-bold gradient-text">🎁 Анимации подарков</h2>
              <Link href="/gifts">
                <Button 
                  className="w-full sm:w-auto hover-lift smooth-transition bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700 text-white border-0 shadow-lg"
                >
                  <Gift className="h-4 w-4 mr-2 animate-bounce-gentle" />
                  Посмотреть подарки
                </Button>
              </Link>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-white/20 shadow-lg">
                <h3 className="text-lg font-semibold mb-4 text-gray-800">Stellar Rocket #111</h3>
                <div className="flex justify-center">
                  <div className="w-32 h-32">
                    <CloverPinAnimation className="w-full h-full" />
                  </div>
                </div>
                <p className="text-sm text-gray-600 mt-4 text-center">
                  Эксклюзивная ракета с Telegram
                </p>
              </div>
            </div>
          </div>

          {/* Секция уведомлений с анимацией */}
          <div className="animate-fade-in-up" style={{animationDelay: '1.0s'}}>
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
