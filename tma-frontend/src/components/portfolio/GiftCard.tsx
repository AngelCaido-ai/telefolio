'use client'

import { Card, CardContent } from '@/components/ui/Card'
import { GiftAnimation } from './GiftAnimation'
import { formatCurrency, formatPercentage, formatDate } from '@/lib/utils'
import { TrendingUp, TrendingDown } from 'lucide-react'

interface Gift {
  id: number | string
  gift_name: string
  gift_model: string
  gift_background?: string
  gift_symbol?: string
  rarity?: string
  quantity: number
  buy_price: number
  current_price: number
  total_value: number
  profit_loss: number
  profit_percentage: number
  status: string
  created_at: string
}

interface GiftCardProps {
  gift: Gift
  index: number
}

export function GiftCard({ gift, index }: GiftCardProps) {
  const isProfit = gift.profit_loss >= 0
  const ProfitIcon = isProfit ? TrendingUp : TrendingDown

  // Извлекаем слаг из названия подарка для анимации
  const getGiftSlug = (giftName: string): string => {
    // Простая логика для извлечения слага
    // В реальном приложении это должно быть более точным
    const slugMap: Record<string, string> = {
      'Clover Pin': 'cloverpin-111',
      'Star': 'star-1',
      'Heart': 'heart-1',
      'Fire': 'fire-1',
      'Thumbs Up': 'thumbs-up-1',
      'Party Popper': 'party-popper-1',
      'Tada': 'tada-1',
      'Confetti Ball': 'confetti-ball-1',
    }
    
    return slugMap[giftName] || 'cloverpin-111' // fallback
  }

  const giftSlug = getGiftSlug(gift.gift_name)

  return (
    <Card className="hover-lift smooth-transition glass-effect border-0 shadow-lg">
      <CardContent className="p-4">
        <div className="flex items-center space-x-4">
          {/* Анимация подарка */}
          <div className="flex-shrink-0">
            <GiftAnimation
              slug={giftSlug}
              width={80}
              height={80}
              loop={true}
              autoplay={true}
              showBackground={true}
              showSymbol={true}
              className="rounded-lg"
            />
          </div>

          {/* Информация о подарке */}
          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-lg font-semibold text-gray-900 truncate">
                  {gift.gift_name}
                </h3>
                <p className="text-sm text-gray-500">
                  {gift.gift_model} • {gift.quantity} шт.
                </p>
                {gift.rarity && (
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800 mt-1">
                    {gift.rarity}
                  </span>
                )}
              </div>
              
              <div className="text-right">
                <div className="text-lg font-bold text-gray-900">
                  {formatCurrency(gift.total_value)}
                </div>
                <div className="flex items-center gap-1">
                  <ProfitIcon className={`h-3 w-3 ${isProfit ? 'text-green-600' : 'text-red-600'}`} />
                  <span className={`text-sm font-medium ${isProfit ? 'text-green-600' : 'text-red-600'}`}>
                    {formatCurrency(gift.profit_loss)}
                  </span>
                </div>
                <div className={`text-xs ${isProfit ? 'text-green-600' : 'text-red-600'}`}>
                  {formatPercentage(gift.profit_percentage)}
                </div>
              </div>
            </div>

            {/* Детали */}
            <div className="mt-3 grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-gray-500">Покупка:</span>
                <div className="font-medium">{formatCurrency(gift.buy_price)}</div>
              </div>
              <div>
                <span className="text-gray-500">Текущая:</span>
                <div className="font-medium">{formatCurrency(gift.current_price)}</div>
              </div>
            </div>

            {/* Статус и дата */}
            <div className="mt-3 flex items-center justify-between">
              <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                gift.status === 'active' 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-gray-100 text-gray-800'
              }`}>
                {gift.status === 'active' ? 'Активна' : 'Закрыта'}
              </span>
              <span className="text-xs text-gray-500">
                {formatDate(gift.created_at)}
              </span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
