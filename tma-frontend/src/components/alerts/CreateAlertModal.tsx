'use client'

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { apiClient, Alert } from '@/lib/api'
import { Bell, X } from 'lucide-react'

interface CreateAlertModalProps {
  isOpen: boolean
  onClose: () => void
  assetName?: string
}

export function CreateAlertModal({ isOpen, onClose, assetName }: CreateAlertModalProps) {
  const [formData, setFormData] = useState({
    asset_name: assetName || '',
    rule_type: 'price_above' as Alert['rule_type'],
    threshold_value: '',
    threshold_unit: 'absolute' as Alert['threshold_unit'],
  })

  const queryClient = useQueryClient()

  const createAlertMutation = useMutation({
    mutationFn: (alert: Omit<Alert, 'id' | 'created_at'>) => apiClient.createAlert(alert),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
      onClose()
      setFormData({
        asset_name: '',
        rule_type: 'price_above',
        threshold_value: '',
        threshold_unit: 'absolute',
      })
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!formData.asset_name || !formData.threshold_value) {
      return
    }

    createAlertMutation.mutate({
      asset_name: formData.asset_name,
      rule_type: formData.rule_type,
      threshold_value: parseFloat(formData.threshold_value),
      threshold_unit: formData.threshold_unit,
      is_active: true,
    })
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
      <Card className="w-full max-w-md">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-5 w-5" />
            Создать уведомление
          </CardTitle>
          <Button variant="ghost" size="icon" onClick={onClose}>
            <X className="h-4 w-4" />
          </Button>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">
                Название актива
              </label>
              <input
                type="text"
                value={formData.asset_name}
                onChange={(e) => setFormData({ ...formData, asset_name: e.target.value })}
                className="w-full px-3 py-2 border rounded-md"
                placeholder="Введите название актива"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">
                Тип правила
              </label>
              <select
                value={formData.rule_type}
                onChange={(e) => setFormData({ ...formData, rule_type: e.target.value as Alert['rule_type'] })}
                className="w-full px-3 py-2 border rounded-md"
              >
                <option value="price_above">Цена выше</option>
                <option value="price_below">Цена ниже</option>
                <option value="profit_above">Прибыль выше</option>
                <option value="profit_below">Прибыль ниже</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">
                Пороговое значение
              </label>
              <input
                type="number"
                step="0.01"
                value={formData.threshold_value}
                onChange={(e) => setFormData({ ...formData, threshold_value: e.target.value })}
                className="w-full px-3 py-2 border rounded-md"
                placeholder="0.00"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">
                Единица измерения
              </label>
              <select
                value={formData.threshold_unit}
                onChange={(e) => setFormData({ ...formData, threshold_unit: e.target.value as Alert['threshold_unit'] })}
                className="w-full px-3 py-2 border rounded-md"
              >
                <option value="absolute">Абсолютное значение (USD)</option>
                <option value="percentage">Процент (%)</option>
              </select>
            </div>

            <div className="flex gap-2 pt-4">
              <Button type="submit" className="flex-1" disabled={createAlertMutation.isPending}>
                {createAlertMutation.isPending ? 'Создание...' : 'Создать'}
              </Button>
              <Button type="button" variant="outline" onClick={onClose}>
                Отмена
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
