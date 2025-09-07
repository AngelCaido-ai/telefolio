'use client'

import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { X, DollarSign } from 'lucide-react'

interface ClosePositionModalProps {
  isOpen: boolean
  onClose: () => void
  position: any
  onConfirm: (sellPrice: number, sellCurrency: string) => Promise<void>
}

export function ClosePositionModal({ isOpen, onClose, position, onConfirm }: ClosePositionModalProps) {
  const [sellPrice, setSellPrice] = useState('')
  const [sellCurrency, setSellCurrency] = useState('USD')
  const [isLoading, setIsLoading] = useState(false)

  if (!isOpen) return null

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!sellPrice || parseFloat(sellPrice) <= 0) return

    setIsLoading(true)
    try {
      await onConfirm(parseFloat(sellPrice), sellCurrency)
      onClose()
      setSellPrice('')
    } catch (error) {
      console.error('Ошибка при закрытии позиции:', error)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <Card className="w-full max-w-md glass-effect border-0 shadow-2xl">
        <CardHeader className="bg-gradient-to-r from-orange-50 to-red-50 rounded-t-lg">
          <div className="flex items-center justify-between">
            <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
              <DollarSign className="h-5 w-5" />
              Закрыть позицию
            </CardTitle>
            <Button
              onClick={onClose}
              variant="ghost"
              size="sm"
              className="h-8 w-8 p-0 hover:bg-red-100"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        </CardHeader>
        <CardContent className="p-6">
          <div className="mb-4">
            <h3 className="font-medium text-gray-900 mb-2">{position?.asset_name}</h3>
            <div className="text-sm text-gray-600 space-y-1">
              <div>Количество: {position?.quantity}</div>
              <div>Цена покупки: {position?.buy_price} {position?.buy_currency}</div>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Цена продажи
              </label>
              <div className="flex gap-2">
                <input
                  type="number"
                  step="0.01"
                  value={sellPrice}
                  onChange={(e) => setSellPrice(e.target.value)}
                  placeholder="0.00"
                  className="flex-1 px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-transparent"
                  required
                />
                <select
                  value={sellCurrency}
                  onChange={(e) => setSellCurrency(e.target.value)}
                  className="px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-transparent"
                >
                  <option value="USD">🇺🇸 USD</option>
                  <option value="TON">💎 TON</option>
                  <option value="STARS">⭐ STARS</option>
                </select>
              </div>
            </div>

            <div className="flex gap-3 pt-4">
              <Button
                type="button"
                onClick={onClose}
                variant="outline"
                className="flex-1"
                disabled={isLoading}
              >
                Отмена
              </Button>
              <Button
                type="submit"
                className="flex-1 bg-gradient-to-r from-orange-500 to-red-500 hover:from-orange-600 hover:to-red-600"
                disabled={isLoading || !sellPrice || parseFloat(sellPrice) <= 0}
              >
                {isLoading ? (
                  <>
                    <LoadingSpinner />
                    Закрытие...
                  </>
                ) : (
                  'Закрыть позицию'
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
