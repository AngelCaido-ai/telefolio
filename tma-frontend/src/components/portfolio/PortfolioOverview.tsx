'use client'

import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { apiClient, PortfolioStats } from '@/lib/api'
import { formatCurrency, formatPercentage } from '@/lib/utils'
import { TrendingUp, TrendingDown, DollarSign, Package } from 'lucide-react'

export function PortfolioOverview() {
  const { data: stats, isLoading, error } = useQuery({
    queryKey: ['portfolio-stats'],
    queryFn: () => apiClient.getPortfolioStats(),
  })

  if (isLoading) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="flex items-center justify-center">
            <LoadingSpinner />
          </div>
        </CardContent>
      </Card>
    )
  }

  if (error) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center text-red-600">
            Ошибка загрузки статистики портфеля
          </div>
        </CardContent>
      </Card>
    )
  }

  const portfolioData = stats?.data

  if (!portfolioData) {
    return null
  }

  const isProfit = portfolioData.total_profit >= 0
  const ProfitIcon = isProfit ? TrendingUp : TrendingDown

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <Card className="hover-lift smooth-transition glass-effect border-0 shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-gray-700">Общая стоимость</CardTitle>
          <div className="p-2 bg-gradient-to-br from-green-400 to-emerald-500 rounded-lg">
            <DollarSign className="h-4 w-4 text-white" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-gray-800">
            {formatCurrency(portfolioData.total_value)}
          </div>
          <p className="text-xs text-gray-500 mt-1">Текущая стоимость портфеля</p>
        </CardContent>
      </Card>

      <Card className="hover-lift smooth-transition glass-effect border-0 shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-gray-700">Общая прибыль</CardTitle>
          <div className={`p-2 rounded-lg ${isProfit ? 'bg-gradient-to-br from-green-400 to-emerald-500' : 'bg-gradient-to-br from-red-400 to-rose-500'}`}>
            <ProfitIcon className="h-4 w-4 text-white" />
          </div>
        </CardHeader>
        <CardContent>
          <div className={`text-2xl font-bold ${isProfit ? 'text-green-600' : 'text-red-600'}`}>
            {formatCurrency(portfolioData.total_profit)}
          </div>
          <p className="text-xs text-gray-500 mt-1">
            {formatPercentage(portfolioData.profit_percentage)} от общей стоимости
          </p>
        </CardContent>
      </Card>

      <Card className="hover-lift smooth-transition glass-effect border-0 shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-gray-700">Активные позиции</CardTitle>
          <div className="p-2 bg-gradient-to-br from-blue-400 to-indigo-500 rounded-lg">
            <Package className="h-4 w-4 text-white" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-gray-800">
            {portfolioData.active_positions}
          </div>
          <p className="text-xs text-gray-500 mt-1">
            из {portfolioData.total_positions} всего позиций
          </p>
        </CardContent>
      </Card>

      <Card className="hover-lift smooth-transition glass-effect border-0 shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-gray-700">Закрытые позиции</CardTitle>
          <div className="p-2 bg-gradient-to-br from-purple-400 to-pink-500 rounded-lg">
            <Package className="h-4 w-4 text-white" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-gray-800">
            {portfolioData.closed_positions}
          </div>
          <p className="text-xs text-gray-500 mt-1">
            завершённых сделок
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
