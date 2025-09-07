'use client'

import { useState } from 'react'
import { PortfolioOverview } from '@/components/portfolio/PortfolioOverview'
import { PortfolioTable } from '@/components/portfolio/PortfolioTable'
import { PortfolioChart } from '@/components/portfolio/PortfolioChart'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { Button } from '@/components/ui/Button'
import { useTelegramAuth } from '@/hooks/useTelegramAuth'
import { ArrowLeft, RefreshCw, TrendingUp, TrendingDown, DollarSign, Lock } from 'lucide-react'
import Link from 'next/link'

export default function PortfolioPage() {
  const { initData, isLoading, error } = useTelegramAuth()
  const [activeTab, setActiveTab] = useState<'overview' | 'positions' | 'chart' | 'closed'>('overview')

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
        {/* Заголовок */}
        <div className="mb-8 animate-fade-in-up">
          <div className="flex items-center gap-4 mb-6">
            <Link href="/">
              <Button variant="outline" size="sm" className="hover-lift smooth-transition">
                <ArrowLeft className="h-4 w-4 mr-2" />
                Назад
              </Button>
            </Link>
            <div>
              <h1 className="text-3xl md:text-4xl font-bold gradient-text">
                📊 Портфель
              </h1>
              <p className="text-lg text-gray-600">
                Управление вашими инвестициями
              </p>
            </div>
          </div>
        </div>

        {/* Табы навигации */}
        <div className="mb-8 animate-fade-in-up" style={{animationDelay: '0.2s'}}>
          <div className="flex flex-wrap gap-2 bg-white/80 backdrop-blur-sm rounded-xl p-2 border border-white/20 shadow-lg">
            <Button
              variant={activeTab === 'overview' ? 'default' : 'ghost'}
              onClick={() => setActiveTab('overview')}
              className="flex items-center gap-2 hover-lift smooth-transition"
            >
              <DollarSign className="h-4 w-4" />
              Обзор
            </Button>
            <Button
              variant={activeTab === 'positions' ? 'default' : 'ghost'}
              onClick={() => setActiveTab('positions')}
              className="flex items-center gap-2 hover-lift smooth-transition"
            >
              <TrendingUp className="h-4 w-4" />
              Позиции
            </Button>
            <Button
              variant={activeTab === 'chart' ? 'default' : 'ghost'}
              onClick={() => setActiveTab('chart')}
              className="flex items-center gap-2 hover-lift smooth-transition"
            >
              <TrendingDown className="h-4 w-4" />
              График
            </Button>
            <Button
              variant={activeTab === 'closed' ? 'default' : 'ghost'}
              onClick={() => setActiveTab('closed')}
              className="flex items-center gap-2 hover-lift smooth-transition"
            >
              <Lock className="h-4 w-4" />
              Закрытые
            </Button>
          </div>
        </div>

        {/* Контент в зависимости от активного таба */}
        <div className="animate-fade-in-up" style={{animationDelay: '0.4s'}}>
          {activeTab === 'overview' && (
            <div className="space-y-6">
              <PortfolioOverview />
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-white/20 shadow-lg">
                  <h3 className="text-lg font-semibold mb-4 text-gray-800">📈 Топ роста</h3>
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Stellar Rocket #111</span>
                      <span className="text-sm font-medium text-green-600">+15.2%</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Clover Pin #42</span>
                      <span className="text-sm font-medium text-green-600">+8.7%</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Star Collection #5</span>
                      <span className="text-sm font-medium text-green-600">+3.1%</span>
                    </div>
                  </div>
                </div>
                
                <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-white/20 shadow-lg">
                  <h3 className="text-lg font-semibold mb-4 text-gray-800">📉 Топ падения</h3>
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Moon Gift #23</span>
                      <span className="text-sm font-medium text-red-600">-5.3%</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Sun Collection #12</span>
                      <span className="text-sm font-medium text-red-600">-2.8%</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Rainbow Pin #7</span>
                      <span className="text-sm font-medium text-red-600">-1.2%</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'positions' && (
            <PortfolioTable />
          )}

          {activeTab === 'chart' && (
            <PortfolioChart />
          )}

          {activeTab === 'closed' && (
            <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-white/20 shadow-lg">
              <h3 className="text-lg font-semibold mb-4 text-gray-800">🔒 Закрытые позиции</h3>
              <div className="text-center py-8 text-gray-500">
                <Lock className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>Закрытых позиций пока нет</p>
                <p className="text-sm">Закройте позицию, чтобы увидеть её здесь</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </main>
  )
}
