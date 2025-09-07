'use client'

import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { GiftCard } from './GiftCard'
import { apiClient, Position } from '@/lib/api'
import { formatCurrency, formatPercentage, formatDate } from '@/lib/utils'
import { TrendingUp, TrendingDown, Package } from 'lucide-react'

export function PortfolioTable() {
  const { data: positions, isLoading, error } = useQuery({
    queryKey: ['positions'],
    queryFn: () => apiClient.getPositions(),
  })

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Позиции портфеля</CardTitle>
        </CardHeader>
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
        <CardHeader>
          <CardTitle>Позиции портфеля</CardTitle>
        </CardHeader>
        <CardContent className="p-6">
          <div className="text-center text-red-600">
            Ошибка загрузки позиций
          </div>
        </CardContent>
      </Card>
    )
  }

  const positionsData = positions?.data || []

  return (
    <Card className="glass-effect border-0 shadow-lg">
      <CardHeader className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-t-lg">
        <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
          📊 Позиции портфеля
        </CardTitle>
      </CardHeader>
      <CardContent>
        {/* Мобильная версия - карточки подарков */}
        <div className="block md:hidden space-y-4">
          {positionsData.map((position, index) => (
            <GiftCard 
              key={position.id} 
              gift={{
                id: position.id,
                gift_name: position.asset_name,
                gift_model: position.asset_type,
                gift_background: position.asset_background,
                gift_symbol: position.asset_symbol,
                rarity: position.asset_rarity,
                quantity: position.quantity,
                buy_price: position.buy_price,
                current_price: position.current_price,
                total_value: position.total_value,
                profit_loss: position.profit_loss,
                profit_percentage: position.profit_percentage,
                status: position.status,
                created_at: position.created_at
              }}
              index={index}
            />
          ))}
        </div>

        {/* Десктопная версия - таблица */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b">
                <th className="text-left p-2">Актив</th>
                <th className="text-left p-2">Тип</th>
                <th className="text-left p-2">Количество</th>
                <th className="text-left p-2">Цена покупки</th>
                <th className="text-left p-2">Текущая цена</th>
                <th className="text-left p-2">Стоимость</th>
                <th className="text-left p-2">P&L</th>
                <th className="text-left p-2">Статус</th>
                <th className="text-left p-2">Дата</th>
              </tr>
            </thead>
            <tbody>
              {positionsData.map((position) => {
                const isProfit = position.profit_loss >= 0
                const ProfitIcon = isProfit ? TrendingUp : TrendingDown
                
                return (
                  <tr key={position.id} className="border-b hover:bg-muted/50">
                    <td className="p-2 font-medium">{position.asset_name}</td>
                    <td className="p-2 text-sm text-muted-foreground">
                      {position.asset_type}
                    </td>
                    <td className="p-2">{position.quantity}</td>
                    <td className="p-2">{formatCurrency(position.buy_price)}</td>
                    <td className="p-2">{formatCurrency(position.current_price)}</td>
                    <td className="p-2 font-medium">
                      {formatCurrency(position.total_value)}
                    </td>
                    <td className="p-2">
                      <div className="flex items-center gap-1">
                        <ProfitIcon className={`h-3 w-3 ${isProfit ? 'text-green-600' : 'text-red-600'}`} />
                        <span className={`font-medium ${isProfit ? 'text-green-600' : 'text-red-600'}`}>
                          {formatCurrency(position.profit_loss)}
                        </span>
                        <span className={`text-xs ${isProfit ? 'text-green-600' : 'text-red-600'}`}>
                          ({formatPercentage(position.profit_percentage)})
                        </span>
                      </div>
                    </td>
                    <td className="p-2">
                      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                        position.status === 'active' 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-gray-100 text-gray-800'
                      }`}>
                        {position.status === 'active' ? 'Активна' : 'Закрыта'}
                      </span>
                    </td>
                    <td className="p-2 text-sm text-muted-foreground">
                      {formatDate(position.created_at)}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          
          {positionsData.length === 0 && (
            <div className="text-center py-8 text-muted-foreground">
              <Package className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p>Позиции не найдены</p>
            </div>
          )}
        </div>
        
        {/* Сообщение об отсутствии данных для мобильной версии */}
        {positionsData.length === 0 && (
          <div className="block md:hidden text-center py-8 text-muted-foreground">
            <Package className="h-12 w-12 mx-auto mb-4 opacity-50" />
            <p>Позиции не найдены</p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
