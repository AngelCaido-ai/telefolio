'use client'

import { useState } from 'react'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { AlertsPanel } from '@/components/alerts/AlertsPanel'
import { CreateAlertModal } from '@/components/alerts/CreateAlertModal'
import { useTelegramAuth } from '@/hooks/useTelegramAuth'
import { ArrowLeft, Bell, Plus, Settings, Link as LinkIcon, Edit3 } from 'lucide-react'
import Link from 'next/link'

export default function AlertsPage() {
  const { initData, isLoading, error } = useTelegramAuth()
  const [isCreateAlertOpen, setIsCreateAlertOpen] = useState(false)
  const [activeTab, setActiveTab] = useState<'active' | 'create' | 'settings'>('active')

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
    <main className="min-h-screen bg-gradient-to-br from-purple-50 via-violet-50 to-indigo-50">
      {/* Декоративные элементы */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-gradient-to-br from-purple-400/20 to-violet-400/20 rounded-full blur-3xl animate-pulse-slow"></div>
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-gradient-to-br from-indigo-400/20 to-blue-400/20 rounded-full blur-3xl animate-pulse-slow" style={{animationDelay: '1s'}}></div>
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
                🔔 Алерты
              </h1>
              <p className="text-lg text-gray-600">
                Управление уведомлениями о ценах
              </p>
            </div>
          </div>
        </div>

        {/* Табы навигации */}
        <div className="mb-8 animate-fade-in-up" style={{animationDelay: '0.2s'}}>
          <div className="flex flex-wrap gap-2 bg-white/80 backdrop-blur-sm rounded-xl p-2 border border-white/20 shadow-lg">
            <Button
              variant={activeTab === 'active' ? 'default' : 'ghost'}
              onClick={() => setActiveTab('active')}
              className="flex items-center gap-2 hover-lift smooth-transition"
            >
              <Bell className="h-4 w-4" />
              Мои алерты
            </Button>
            <Button
              variant={activeTab === 'create' ? 'default' : 'ghost'}
              onClick={() => setActiveTab('create')}
              className="flex items-center gap-2 hover-lift smooth-transition"
            >
              <Plus className="h-4 w-4" />
              Создать алерт
            </Button>
            <Button
              variant={activeTab === 'settings' ? 'default' : 'ghost'}
              onClick={() => setActiveTab('settings')}
              className="flex items-center gap-2 hover-lift smooth-transition"
            >
              <Settings className="h-4 w-4" />
              Настройки
            </Button>
          </div>
        </div>

        {/* Контент в зависимости от активного таба */}
        <div className="animate-fade-in-up" style={{animationDelay: '0.4s'}}>
          {activeTab === 'active' && (
            <div className="space-y-6">
              <AlertsPanel />
            </div>
          )}

          {activeTab === 'create' && (
            <div className="space-y-6">
              <Card className="glass-effect border-0 shadow-lg">
                <CardHeader>
                  <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
                    <Plus className="h-5 w-5" />
                    Создание алерта
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-6">
                    <p className="text-gray-600">
                      Выберите способ создания алерта для отслеживания изменений цен на активы.
                    </p>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <Button
                        onClick={() => setIsCreateAlertOpen(true)}
                        className="h-24 flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white border-0 shadow-lg hover-lift smooth-transition"
                      >
                        <LinkIcon className="h-6 w-6" />
                        <span className="font-medium">По ссылке</span>
                        <span className="text-xs opacity-90">Вставьте ссылку на подарок</span>
                      </Button>

                      <Button
                        onClick={() => setIsCreateAlertOpen(true)}
                        className="h-24 flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-green-500 to-green-600 hover:from-green-600 hover:to-green-700 text-white border-0 shadow-lg hover-lift smooth-transition"
                      >
                        <Edit3 className="h-6 w-6" />
                        <span className="font-medium">Вручную</span>
                        <span className="text-xs opacity-90">Введите данные вручную</span>
                      </Button>
                    </div>

                    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                      <h4 className="font-medium text-blue-900 mb-2">💡 Типы алертов:</h4>
                      <ul className="text-sm text-blue-800 space-y-1">
                        <li>• 📈 Цена выше указанного значения</li>
                        <li>• 📉 Цена ниже указанного значения</li>
                        <li>• 📊 Изменение цены на определенный процент</li>
                        <li>• 🔔 Изменение за 24 часа</li>
                      </ul>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}

          {activeTab === 'settings' && (
            <div className="space-y-6">
              <Card className="glass-effect border-0 shadow-lg">
                <CardHeader>
                  <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
                    <Settings className="h-5 w-5" />
                    Настройки уведомлений
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-6">
                    <div className="space-y-4">
                      <div className="flex items-center justify-between">
                        <div>
                          <h4 className="font-medium text-gray-900">Push уведомления</h4>
                          <p className="text-sm text-gray-600">Получать уведомления в Telegram</p>
                        </div>
                        <label className="relative inline-flex items-center cursor-pointer">
                          <input type="checkbox" className="sr-only peer" defaultChecked />
                          <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                        </label>
                      </div>

                      <div className="flex items-center justify-between">
                        <div>
                          <h4 className="font-medium text-gray-900">Email уведомления</h4>
                          <p className="text-sm text-gray-600">Получать уведомления на email</p>
                        </div>
                        <label className="relative inline-flex items-center cursor-pointer">
                          <input type="checkbox" className="sr-only peer" />
                          <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                        </label>
                      </div>

                      <div className="flex items-center justify-between">
                        <div>
                          <h4 className="font-medium text-gray-900">Автоудаление</h4>
                          <p className="text-sm text-gray-600">Удалять алерт после срабатывания</p>
                        </div>
                        <label className="relative inline-flex items-center cursor-pointer">
                          <input type="checkbox" className="sr-only peer" defaultChecked />
                          <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                        </label>
                      </div>
                    </div>

                    <div className="pt-4 border-t border-gray-200">
                      <Button className="w-full bg-gradient-to-r from-purple-500 to-purple-600 hover:from-purple-600 hover:to-purple-700">
                        Сохранить настройки
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      </div>

      <CreateAlertModal
        isOpen={isCreateAlertOpen}
        onClose={() => setIsCreateAlertOpen(false)}
      />
    </main>
  )
}
