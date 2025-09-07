'use client'

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { GiftAnimation } from './GiftAnimation'
import { ClosePositionModal } from './ClosePositionModal'
import { DeletePositionModal } from './DeletePositionModal'
import { apiClient, Position } from '@/lib/api'
import { formatCurrency, formatPercentage, formatDate } from '@/lib/utils'
import { TrendingUp, TrendingDown, Package, DollarSign, Trash2, MoreVertical } from 'lucide-react'
import { useState } from 'react'

export function PortfolioTable() {
  const queryClient = useQueryClient()
  const { data: positions, isLoading, error } = useQuery({
    queryKey: ['positions'],
    queryFn: () => apiClient.getPositions(),
  })

  // Состояние для модальных окон
  const [closeModalOpen, setCloseModalOpen] = useState(false)
  const [deleteModalOpen, setDeleteModalOpen] = useState(false)
  const [selectedPosition, setSelectedPosition] = useState<Position | null>(null)

  // Функции обработки действий
  const handleClosePosition = (position: Position) => {
    setSelectedPosition(position)
    setCloseModalOpen(true)
  }

  const handleDeletePosition = (position: Position) => {
    setSelectedPosition(position)
    setDeleteModalOpen(true)
  }

  const handleConfirmClose = async (sellPrice: number, sellCurrency: string) => {
    if (!selectedPosition) return
    await apiClient.closePosition(selectedPosition.id, {
      sell_price: sellPrice,
      sell_currency: sellCurrency
    })
    queryClient.invalidateQueries({ queryKey: ['positions'] })
    queryClient.invalidateQueries({ queryKey: ['portfolio-stats'] })
  }

  const handleConfirmDelete = async () => {
    if (!selectedPosition) return
    await apiClient.deletePosition(selectedPosition.id)
    queryClient.invalidateQueries({ queryKey: ['positions'] })
    queryClient.invalidateQueries({ queryKey: ['portfolio-stats'] })
  }

  // Функция для получения slug актива
  const getGiftSlug = (position: any): string => {
    // Используем slug из API если есть
    if (position.asset_slug) {
      return position.asset_slug
    }
    
    // Fallback на старую логику если slug нет
    const name = position.asset_name.toLowerCase()
    
    if (name.includes('low rider') || name.includes('lowrider')) {
      return 'lowrider-15729'
    }
    if (name.includes('scared cat') || name.includes('scaredcat')) {
      return 'scaredcat-2617'
    }
    if (name.includes('cloverpin') || name.includes('clover pin')) {
      return 'cloverpin-111'
    }
    if (name.includes('stellar rocket')) {
      return 'stellar-rocket-1'
    }
    
    // Если не найден подходящий slug, возвращаем пустую строку
    return ''
  }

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
    <Card className="glass-effect border-0 shadow-2xl bg-white/95 backdrop-blur-sm">
      <CardHeader className="bg-gradient-to-r from-blue-50 via-indigo-50 to-purple-50 rounded-t-lg border-b border-white/20">
        <CardTitle className="text-2xl font-bold bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 bg-clip-text text-transparent flex items-center gap-3">
          <div className="p-2 bg-gradient-to-r from-blue-500 to-indigo-500 rounded-lg shadow-lg">
            <Package className="h-6 w-6 text-white" />
          </div>
          Позиции портфеля
        </CardTitle>
      </CardHeader>
      <CardContent>
        {/* Мобильная версия - карточки позиций */}
        <div className="block md:hidden space-y-4">
          {positionsData.map((position, index) => (
            <div key={position.id} className="bg-gradient-to-br from-white/90 to-blue-50/50 backdrop-blur-sm rounded-2xl p-5 border border-white/30 shadow-xl hover:shadow-2xl transition-all duration-300 hover:scale-[1.02]">
              <div className="flex items-start gap-4 mb-3">
                {/* Анимация подарка */}
                <div className="flex-shrink-0">
                  <GiftAnimation 
                    slug={getGiftSlug(position)}
                    size={80}
                    className="rounded-lg"
                  />
                </div>
                
                {/* Информация о позиции */}
                <div className="flex-1 min-w-0">
                  <div className="flex justify-between items-start mb-2">
                    <h3 className="font-medium text-gray-900 truncate">{position.asset_name}</h3>
                    <span className={`px-2 py-1 rounded-full text-xs font-medium flex-shrink-0 ${
                      position.profit_loss >= 0 ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                    }`}>
                      {position.profit_percentage >= 0 ? '+' : ''}{position.profit_percentage.toFixed(2)}%
                    </span>
                  </div>
                  <div className="space-y-1 text-sm text-gray-600">
                    <div>Количество: {position.quantity}</div>
                    <div>Цена покупки: {formatCurrency(position.buy_price)}</div>
                    <div>Текущая цена: {formatCurrency(position.current_price)}</div>
                    <div className="font-medium">
                      P&L: {formatCurrency(position.profit_loss)} ({position.profit_percentage >= 0 ? '+' : ''}{position.profit_percentage.toFixed(2)}%)
                    </div>
                  </div>
                  
                  {/* Кнопки действий */}
                  <div className="flex gap-3 mt-4">
                    <Button
                      onClick={() => handleClosePosition(position)}
                      size="sm"
                      className="flex-1 bg-gradient-to-r from-orange-500 to-red-500 hover:from-orange-600 hover:to-red-600 text-white shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-105"
                    >
                      <DollarSign className="h-4 w-4 mr-2" />
                      Закрыть
                    </Button>
                    <Button
                      onClick={() => handleDeletePosition(position)}
                      size="sm"
                      variant="outline"
                      className="flex-1 border-2 border-red-200 text-red-600 hover:bg-red-50 hover:border-red-300 shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-105"
                    >
                      <Trash2 className="h-4 w-4 mr-2" />
                      Удалить
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Десктопная версия - таблица */}
        <div className="hidden md:block overflow-x-auto rounded-xl border border-white/20 shadow-inner">
          <table className="w-full">
            <thead>
              <tr className="bg-gradient-to-r from-gray-50 to-blue-50/50 border-b border-white/30">
                <th className="text-left p-4 font-semibold text-gray-700">Подарок</th>
                <th className="text-left p-4 font-semibold text-gray-700">Актив</th>
                <th className="text-left p-4 font-semibold text-gray-700">Тип</th>
                <th className="text-left p-4 font-semibold text-gray-700">Количество</th>
                <th className="text-left p-4 font-semibold text-gray-700">Цена покупки</th>
                <th className="text-left p-4 font-semibold text-gray-700">Текущая цена</th>
                <th className="text-left p-4 font-semibold text-gray-700">Стоимость</th>
                <th className="text-left p-4 font-semibold text-gray-700">P&L</th>
                <th className="text-left p-4 font-semibold text-gray-700">Статус</th>
                <th className="text-left p-4 font-semibold text-gray-700">Дата</th>
                <th className="text-left p-4 font-semibold text-gray-700">Действия</th>
              </tr>
            </thead>
            <tbody>
              {positionsData.map((position) => {
                const isProfit = position.profit_loss >= 0
                const ProfitIcon = isProfit ? TrendingUp : TrendingDown
                
                return (
                  <tr key={position.id} className="border-b border-white/20 hover:bg-gradient-to-r hover:from-blue-50/50 hover:to-indigo-50/50 transition-all duration-300">
                    <td className="p-4">
                      <GiftAnimation 
                        slug={getGiftSlug(position)}
                        size={50}
                        className="rounded-xl shadow-md"
                      />
                    </td>
                    <td className="p-4 font-semibold text-gray-800">{position.asset_name}</td>
                    <td className="p-4 text-sm text-gray-600">
                      {position.asset_type}
                    </td>
                    <td className="p-4 font-medium">{position.quantity}</td>
                    <td className="p-4 font-medium text-gray-700">{formatCurrency(position.buy_price)}</td>
                    <td className="p-4 font-medium text-gray-700">{formatCurrency(position.current_price)}</td>
                    <td className="p-4 font-bold text-gray-800">
                      {formatCurrency(position.total_value)}
                    </td>
                    <td className="p-4">
                      <div className="flex items-center gap-2">
                        <ProfitIcon className={`h-4 w-4 ${isProfit ? 'text-green-600' : 'text-red-600'}`} />
                        <span className={`font-bold ${isProfit ? 'text-green-600' : 'text-red-600'}`}>
                          {formatCurrency(position.profit_loss)}
                        </span>
                        <span className={`text-sm font-medium ${isProfit ? 'text-green-600' : 'text-red-600'}`}>
                          ({formatPercentage(position.profit_percentage)})
                        </span>
                      </div>
                    </td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold shadow-sm ${
                        position.status === 'active' 
                          ? 'bg-gradient-to-r from-green-100 to-emerald-100 text-green-800 border border-green-200' 
                          : 'bg-gradient-to-r from-gray-100 to-slate-100 text-gray-800 border border-gray-200'
                      }`}>
                        {position.status === 'active' ? 'Активна' : 'Закрыта'}
                      </span>
                    </td>
                    <td className="p-4 text-sm text-gray-600 font-medium">
                      {formatDate(position.created_at)}
                    </td>
                    <td className="p-4">
                      <div className="flex gap-2">
                        <Button
                          onClick={() => handleClosePosition(position)}
                          size="sm"
                          className="bg-gradient-to-r from-orange-500 to-red-500 hover:from-orange-600 hover:to-red-600 text-white px-3 py-2 shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-105"
                        >
                          <DollarSign className="h-4 w-4" />
                        </Button>
                        <Button
                          onClick={() => handleDeletePosition(position)}
                          size="sm"
                          variant="outline"
                          className="border-2 border-red-200 text-red-600 hover:bg-red-50 hover:border-red-300 px-3 py-2 shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-105"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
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
      
      {/* Модальные окна */}
      <ClosePositionModal
        isOpen={closeModalOpen}
        onClose={() => setCloseModalOpen(false)}
        position={selectedPosition}
        onConfirm={handleConfirmClose}
      />
      
      <DeletePositionModal
        isOpen={deleteModalOpen}
        onClose={() => setDeleteModalOpen(false)}
        position={selectedPosition}
        onConfirm={handleConfirmDelete}
      />
    </Card>
  )
}
