'use client'

import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { apiClient } from '@/lib/api'
import { formatCurrency } from '@/lib/utils'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

interface ChartData {
  date: string
  value: number
  profit: number
}

export function PortfolioChart() {
  const { data: positions, isLoading, error } = useQuery({
    queryKey: ['positions'],
    queryFn: () => apiClient.getPositions(),
  })

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>График портфеля</CardTitle>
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
          <CardTitle>График портфеля</CardTitle>
        </CardHeader>
        <CardContent className="p-6">
          <div className="text-center text-red-600">
            Ошибка загрузки данных для графика
          </div>
        </CardContent>
      </Card>
    )
  }

  const positionsData = positions?.data || []

  // Группируем данные по датам для графика
  const chartData: ChartData[] = positionsData.reduce((acc: ChartData[], position) => {
    const date = new Date(position.created_at).toISOString().split('T')[0]
    const existing = acc.find(item => item.date === date)
    
    if (existing) {
      existing.value += position.total_value
      existing.profit += position.profit_loss
    } else {
      acc.push({
        date,
        value: position.total_value,
        profit: position.profit_loss
      })
    }
    
    return acc
  }, []).sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-background border rounded-lg p-3 shadow-lg">
          <p className="text-sm font-medium">{label}</p>
          <p className="text-sm text-blue-600">
            Стоимость: {formatCurrency(payload[0].value)}
          </p>
          <p className="text-sm text-green-600">
            Прибыль: {formatCurrency(payload[1].value)}
          </p>
        </div>
      )
    }
    return null
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>График портфеля</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis 
                dataKey="date" 
                tickFormatter={(value) => new Date(value).toLocaleDateString('ru-RU')}
              />
              <YAxis 
                tickFormatter={(value) => formatCurrency(value)}
              />
              <Tooltip content={<CustomTooltip />} />
              <Line 
                type="monotone" 
                dataKey="value" 
                stroke="#3b82f6" 
                strokeWidth={2}
                name="Стоимость"
              />
              <Line 
                type="monotone" 
                dataKey="profit" 
                stroke="#10b981" 
                strokeWidth={2}
                name="Прибыль"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  )
}
