'use client'

import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { X, Trash2, AlertTriangle } from 'lucide-react'

interface DeletePositionModalProps {
  isOpen: boolean
  onClose: () => void
  position: any
  onConfirm: () => Promise<void>
}

export function DeletePositionModal({ isOpen, onClose, position, onConfirm }: DeletePositionModalProps) {
  const [isLoading, setIsLoading] = useState(false)

  if (!isOpen) return null

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)
    try {
      await onConfirm()
      onClose()
    } catch (error) {
      console.error('Ошибка при удалении позиции:', error)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <Card className="w-full max-w-md glass-effect border-0 shadow-2xl">
        <CardHeader className="bg-gradient-to-r from-red-50 to-pink-50 rounded-t-lg">
          <div className="flex items-center justify-between">
            <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
              <Trash2 className="h-5 w-5" />
              Удалить позицию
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
            <div className="flex items-center gap-2 mb-3">
              <AlertTriangle className="h-5 w-5 text-red-500" />
              <span className="font-medium text-red-700">Внимание!</span>
            </div>
            <p className="text-sm text-gray-600 mb-4">
              Вы собираетесь удалить позицию. Это действие нельзя отменить.
            </p>
            
            <div className="bg-gray-50 rounded-lg p-3">
              <h3 className="font-medium text-gray-900 mb-2">{position?.asset_name}</h3>
              <div className="text-sm text-gray-600 space-y-1">
                <div>Количество: {position?.quantity}</div>
                <div>Цена покупки: {position?.buy_price} {position?.buy_currency}</div>
                <div>Текущая стоимость: {position?.total_value} USD</div>
              </div>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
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
                className="flex-1 bg-gradient-to-r from-red-500 to-pink-500 hover:from-red-600 hover:to-pink-600"
                disabled={isLoading}
              >
                {isLoading ? (
                  <>
                    <LoadingSpinner />
                    Удаление...
                  </>
                ) : (
                  'Удалить позицию'
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
