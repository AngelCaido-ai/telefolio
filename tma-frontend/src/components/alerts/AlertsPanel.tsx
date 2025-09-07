'use client'

import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { apiClient, Alert } from '@/lib/api'
import { formatDate } from '@/lib/utils'
import { Bell, BellOff, TrendingUp, TrendingDown } from 'lucide-react'

export function AlertsPanel() {
  const { data: alerts, isLoading, error } = useQuery({
    queryKey: ['alerts'],
    queryFn: () => apiClient.getAlerts(),
  })

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Уведомления</CardTitle>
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
          <CardTitle>Уведомления</CardTitle>
        </CardHeader>
        <CardContent className="p-6">
          <div className="text-center text-red-600">
            Ошибка загрузки уведомлений
          </div>
        </CardContent>
      </Card>
    )
  }

  const alertsData = alerts?.data || []

  const getAlertIcon = (ruleType: Alert['rule_type']) => {
    switch (ruleType) {
      case 'price_above':
      case 'profit_above':
        return <TrendingUp className="h-4 w-4 text-green-600" />
      case 'price_below':
      case 'profit_below':
        return <TrendingDown className="h-4 w-4 text-red-600" />
      default:
        return <Bell className="h-4 w-4" />
    }
  }

  const getAlertDescription = (alert: Alert) => {
    const { rule_type, threshold_value, threshold_unit } = alert
    
    switch (rule_type) {
      case 'price_above':
        return `Цена выше ${threshold_value} ${threshold_unit === 'absolute' ? 'USD' : '%'}`
      case 'price_below':
        return `Цена ниже ${threshold_value} ${threshold_unit === 'absolute' ? 'USD' : '%'}`
      case 'profit_above':
        return `Прибыль выше ${threshold_value} ${threshold_unit === 'absolute' ? 'USD' : '%'}`
      case 'profit_below':
        return `Прибыль ниже ${threshold_value} ${threshold_unit === 'absolute' ? 'USD' : '%'}`
      default:
        return 'Неизвестное правило'
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Уведомления</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {alertsData.map((alert) => (
            <div
              key={alert.id}
              className="flex items-center justify-between p-4 border rounded-lg hover:bg-muted/50"
            >
              <div className="flex items-center gap-3">
                {getAlertIcon(alert.rule_type)}
                <div>
                  <div className="font-medium">{alert.asset_name}</div>
                  <div className="text-sm text-muted-foreground">
                    {getAlertDescription(alert)}
                  </div>
                  <div className="text-xs text-muted-foreground">
                    Создано: {formatDate(alert.created_at)}
                  </div>
                </div>
              </div>
              
              <div className="flex items-center gap-2">
                {alert.is_active ? (
                  <Bell className="h-4 w-4 text-green-600" />
                ) : (
                  <BellOff className="h-4 w-4 text-gray-400" />
                )}
                <span className={`text-xs px-2 py-1 rounded-full ${
                  alert.is_active 
                    ? 'bg-green-100 text-green-800' 
                    : 'bg-gray-100 text-gray-800'
                }`}>
                  {alert.is_active ? 'Активно' : 'Неактивно'}
                </span>
              </div>
            </div>
          ))}
          
          {alertsData.length === 0 && (
            <div className="text-center py-8 text-muted-foreground">
              <Bell className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p>Уведомления не настроены</p>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
