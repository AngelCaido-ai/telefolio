'use client'

import { useState } from 'react'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { useTelegramAuth } from '@/hooks/useTelegramAuth'
import { apiClient } from '@/lib/api'
import { ArrowLeft, Search, Gift, DollarSign, Hash, Calendar, Link as LinkIcon } from 'lucide-react'
import Link from 'next/link'

export default function AddPositionPage() {
  const { initData, isLoading, error } = useTelegramAuth()
  const [step, setStep] = useState<'asset' | 'details' | 'confirm'>('asset')
  const [selectedAsset, setSelectedAsset] = useState<any>(null)
  const [telegramLink, setTelegramLink] = useState('')
  const [isParsingLink, setIsParsingLink] = useState(false)
  const [formData, setFormData] = useState({
    quantity: '',
    buyPrice: '',
    currency: 'STARS',
    note: ''
  })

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

  const handleAssetSelect = (asset: any) => {
    setSelectedAsset(asset)
    setStep('details')
  }

  const handleParseLink = async () => {
    if (!telegramLink.trim()) return
    
    setIsParsingLink(true)
    try {
      const response = await apiClient.createPositionFromLink({
        link: telegramLink,
        quantity: parseFloat(formData.quantity) || 1,
        buy_price: parseFloat(formData.buyPrice) || 0,
        buy_currency: formData.currency
      })
      
      if (response.success) {
        setSelectedAsset(response.data)
        setStep('confirm')
      }
    } catch (error) {
      console.error('Ошибка парсинга ссылки:', error)
      alert('Ошибка при парсинге ссылки. Проверьте формат ссылки.')
    } finally {
      setIsParsingLink(false)
    }
  }

  const handleSubmit = () => {
    // Здесь будет логика отправки данных
    console.log('Добавление позиции:', { selectedAsset, formData })
    setStep('confirm')
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-green-50 via-emerald-50 to-teal-50">
      {/* Декоративные элементы */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-gradient-to-br from-green-400/20 to-emerald-400/20 rounded-full blur-3xl animate-pulse-slow"></div>
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-gradient-to-br from-teal-400/20 to-cyan-400/20 rounded-full blur-3xl animate-pulse-slow" style={{animationDelay: '1s'}}></div>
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
                ➕ Добавить позицию
              </h1>
              <p className="text-lg text-gray-600">
                Добавьте новый актив в ваш портфель
              </p>
            </div>
          </div>
        </div>

        {/* Прогресс */}
        <div className="mb-8 animate-fade-in-up" style={{animationDelay: '0.2s'}}>
          <div className="flex items-center justify-center space-x-4">
            <div className={`flex items-center justify-center w-8 h-8 rounded-full ${step === 'asset' ? 'bg-green-500 text-white' : step === 'details' || step === 'confirm' ? 'bg-green-200 text-green-700' : 'bg-gray-200 text-gray-500'}`}>
              1
            </div>
            <div className={`w-16 h-1 ${step === 'details' || step === 'confirm' ? 'bg-green-500' : 'bg-gray-200'}`}></div>
            <div className={`flex items-center justify-center w-8 h-8 rounded-full ${step === 'details' ? 'bg-green-500 text-white' : step === 'confirm' ? 'bg-green-200 text-green-700' : 'bg-gray-200 text-gray-500'}`}>
              2
            </div>
            <div className={`w-16 h-1 ${step === 'confirm' ? 'bg-green-500' : 'bg-gray-200'}`}></div>
            <div className={`flex items-center justify-center w-8 h-8 rounded-full ${step === 'confirm' ? 'bg-green-500 text-white' : 'bg-gray-200 text-gray-500'}`}>
              3
            </div>
          </div>
        </div>

        {/* Контент в зависимости от шага */}
        <div className="animate-fade-in-up" style={{animationDelay: '0.4s'}}>
          {step === 'asset' && (
            <Card className="glass-effect border-0 shadow-lg">
              <CardHeader>
                <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
                  <Gift className="h-5 w-5" />
                  Выберите актив
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {/* Ввод Telegram ссылки */}
                  <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                    <h3 className="font-medium text-blue-900 mb-3 flex items-center gap-2">
                      <LinkIcon className="h-4 w-4" />
                      Добавить из Telegram ссылки
                    </h3>
                    <div className="space-y-3">
                      <div className="relative">
                        <input
                          type="text"
                          value={telegramLink}
                          onChange={(e) => setTelegramLink(e.target.value)}
                          placeholder="https://t.me/nft/LowRider-15729"
                          className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        />
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <input
                          type="number"
                          value={formData.quantity}
                          onChange={(e) => setFormData({...formData, quantity: e.target.value})}
                          placeholder="Количество"
                          className="px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        />
                        <input
                          type="number"
                          step="0.01"
                          value={formData.buyPrice}
                          onChange={(e) => setFormData({...formData, buyPrice: e.target.value})}
                          placeholder="Цена покупки"
                          className="px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        />
                      </div>
                      <select
                        value={formData.currency}
                        onChange={(e) => setFormData({...formData, currency: e.target.value})}
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      >
                        <option value="STARS">⭐ STARS</option>
                        <option value="TON">💎 TON</option>
                        <option value="USD">🇺🇸 USD</option>
                      </select>
                      <Button
                        onClick={handleParseLink}
                        disabled={!telegramLink.trim() || isParsingLink}
                        className="w-full bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700"
                      >
                        {isParsingLink ? (
                          <>
                            <LoadingSpinner />
                            Парсинг...
                          </>
                        ) : (
                          'Добавить из ссылки'
                        )}
                      </Button>
                    </div>
                  </div>

                  <div className="text-center text-gray-500 text-sm">
                    или
                  </div>

                  {/* Поиск */}
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
                    <input
                      type="text"
                      placeholder="Поиск активов..."
                      className="w-full pl-10 pr-4 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                    />
                  </div>

                  {/* Список активов */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {[
                      { id: 1, name: 'Stellar Rocket #111', rarity: 'Legendary', price: '150.00' },
                      { id: 2, name: 'Clover Pin #42', rarity: 'Rare', price: '75.50' },
                      { id: 3, name: 'Star Collection #5', rarity: 'Common', price: '25.00' },
                      { id: 4, name: 'Moon Gift #23', rarity: 'Epic', price: '200.00' },
                    ].map((asset) => (
                      <div
                        key={asset.id}
                        onClick={() => handleAssetSelect(asset)}
                        className="p-4 border border-gray-200 rounded-lg hover:border-green-500 hover:shadow-md cursor-pointer transition-all duration-200 hover-lift"
                      >
                        <div className="flex justify-between items-start mb-2">
                          <h3 className="font-medium text-gray-900">{asset.name}</h3>
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                            asset.rarity === 'Legendary' ? 'bg-purple-100 text-purple-800' :
                            asset.rarity === 'Epic' ? 'bg-blue-100 text-blue-800' :
                            asset.rarity === 'Rare' ? 'bg-green-100 text-green-800' :
                            'bg-gray-100 text-gray-800'
                          }`}>
                            {asset.rarity}
                          </span>
                        </div>
                        <p className="text-sm text-gray-600">Текущая цена: {asset.price} STARS</p>
                      </div>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {step === 'details' && selectedAsset && (
            <Card className="glass-effect border-0 shadow-lg">
              <CardHeader>
                <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
                  <DollarSign className="h-5 w-5" />
                  Детали позиции
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-6">
                  {/* Выбранный актив */}
                  <div className="p-4 bg-gray-50 rounded-lg">
                    <h3 className="font-medium text-gray-900 mb-1">{selectedAsset.name}</h3>
                    <p className="text-sm text-gray-600">Текущая цена: {selectedAsset.price} STARS</p>
                  </div>

                  {/* Форма */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        <Hash className="h-4 w-4 inline mr-1" />
                        Количество
                      </label>
                      <input
                        type="number"
                        value={formData.quantity}
                        onChange={(e) => setFormData({...formData, quantity: e.target.value})}
                        placeholder="1"
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        <DollarSign className="h-4 w-4 inline mr-1" />
                        Цена покупки
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        value={formData.buyPrice}
                        onChange={(e) => setFormData({...formData, buyPrice: e.target.value})}
                        placeholder="0.00"
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Валюта
                      </label>
                      <select
                        value={formData.currency}
                        onChange={(e) => setFormData({...formData, currency: e.target.value})}
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                      >
                        <option value="STARS">⭐ STARS</option>
                        <option value="TON">💎 TON</option>
                        <option value="USD">🇺🇸 USD</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        <Calendar className="h-4 w-4 inline mr-1" />
                        Дата покупки
                      </label>
                      <input
                        type="date"
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Заметка (необязательно)
                    </label>
                    <textarea
                      value={formData.note}
                      onChange={(e) => setFormData({...formData, note: e.target.value})}
                      placeholder="Добавьте заметку к позиции..."
                      rows={3}
                      className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                    />
                  </div>

                  <div className="flex gap-4">
                    <Button
                      variant="outline"
                      onClick={() => setStep('asset')}
                      className="flex-1"
                    >
                      Назад
                    </Button>
                    <Button
                      onClick={handleSubmit}
                      className="flex-1 bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700"
                    >
                      Продолжить
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {step === 'confirm' && (
            <Card className="glass-effect border-0 shadow-lg">
              <CardHeader>
                <CardTitle className="text-xl font-bold gradient-text flex items-center gap-2">
                  ✅ Подтверждение
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-6">
                  <div className="p-4 bg-green-50 rounded-lg">
                    <h3 className="font-medium text-green-900 mb-2">Позиция успешно добавлена!</h3>
                    <p className="text-sm text-green-700">
                      {selectedAsset?.name} добавлен в ваш портфель
                    </p>
                  </div>

                  <div className="flex gap-4">
                    <Link href="/portfolio" className="flex-1">
                      <Button className="w-full bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700">
                        Перейти к портфелю
                      </Button>
                    </Link>
                    <Link href="/add-position" className="flex-1">
                      <Button variant="outline" className="w-full">
                        Добавить еще
                      </Button>
                    </Link>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </main>
  )
}
