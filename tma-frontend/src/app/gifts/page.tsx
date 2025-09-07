'use client'

import { useState } from 'react'
import { GiftAnimation } from '@/components/portfolio/GiftAnimation'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'

// Популярные подарки Telegram
const popularGifts = [
  { slug: 'stellarrocket-111', name: 'Stellar Rocket #111', description: 'Эксклюзивная ракета с Telegram' },
  { slug: 'star-1', name: 'Star', description: 'Звезда' },
  { slug: 'heart-1', name: 'Heart', description: 'Сердце' },
  { slug: 'fire-1', name: 'Fire', description: 'Огонь' },
  { slug: 'thumbs-up-1', name: 'Thumbs Up', description: 'Большой палец вверх' },
  { slug: 'party-popper-1', name: 'Party Popper', description: 'Хлопушка' },
  { slug: 'tada-1', name: 'Tada', description: 'Тада!' },
  { slug: 'confetti-ball-1', name: 'Confetti Ball', description: 'Конфетти' },
]

export default function GiftsPage() {
  const [selectedGift, setSelectedGift] = useState('stellarrocket-111')
  const [animationSettings, setAnimationSettings] = useState({
    loop: true,
    autoplay: true,
    showBackground: true,
    showSymbol: true,
  })

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 p-6">
      <div className="max-w-6xl mx-auto">
        {/* Заголовок */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold gradient-text mb-4">
            🎁 Анимации подарков Telegram
          </h1>
          <p className="text-lg text-gray-600">
            Оригинальные Lottie-анимации из Fragment API
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Левая колонка - настройки и список подарков */}
          <div className="space-y-6">
            {/* Настройки анимации */}
            <Card>
              <CardHeader>
                <CardTitle>Настройки анимации</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="loop"
                    checked={animationSettings.loop}
                    onChange={(e) => setAnimationSettings(prev => ({ ...prev, loop: e.target.checked }))}
                    className="rounded"
                  />
                  <label htmlFor="loop" className="text-sm">Зацикливать анимацию</label>
                </div>
                
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="autoplay"
                    checked={animationSettings.autoplay}
                    onChange={(e) => setAnimationSettings(prev => ({ ...prev, autoplay: e.target.checked }))}
                    className="rounded"
                  />
                  <label htmlFor="autoplay" className="text-sm">Автозапуск</label>
                </div>
                
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="showBackground"
                    checked={animationSettings.showBackground}
                    onChange={(e) => setAnimationSettings(prev => ({ ...prev, showBackground: e.target.checked }))}
                    className="rounded"
                  />
                  <label htmlFor="showBackground" className="text-sm">Показывать фон</label>
                </div>
                
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="showSymbol"
                    checked={animationSettings.showSymbol}
                    onChange={(e) => setAnimationSettings(prev => ({ ...prev, showSymbol: e.target.checked }))}
                    className="rounded"
                  />
                  <label htmlFor="showSymbol" className="text-sm">Показывать символ</label>
                </div>
              </CardContent>
            </Card>

            {/* Список подарков */}
            <Card>
              <CardHeader>
                <CardTitle>Выберите подарок</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-2">
                  {popularGifts.map((gift) => (
                    <Button
                      key={gift.slug}
                      variant={selectedGift === gift.slug ? 'default' : 'outline'}
                      onClick={() => setSelectedGift(gift.slug)}
                      className="text-xs h-auto p-2 flex flex-col items-center"
                    >
                      <span className="font-medium">{gift.name}</span>
                      <span className="text-xs opacity-70">{gift.description}</span>
                    </Button>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Информация о текущем подарке */}
            <Card>
              <CardHeader>
                <CardTitle>Информация</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2 text-sm">
                  <p><strong>Slug:</strong> {selectedGift}</p>
                  <p><strong>API URL:</strong></p>
                  <code className="block bg-gray-100 p-2 rounded text-xs break-all">
                    https://nft.fragment.com/gift/{selectedGift}.json
                  </code>
                  <p><strong>Lottie URL:</strong></p>
                  <code className="block bg-gray-100 p-2 rounded text-xs break-all">
                    https://nft.fragment.com/gift/{selectedGift}.lottie.json
                  </code>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Правая колонка - превью анимации */}
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Превью анимации</CardTitle>
              </CardHeader>
              <CardContent className="flex justify-center">
                <GiftAnimation
                  slug={selectedGift}
                  width={280}
                  height={280}
                  loop={animationSettings.loop}
                  autoplay={animationSettings.autoplay}
                  showBackground={animationSettings.showBackground}
                  showSymbol={animationSettings.showSymbol}
                  className="border rounded-lg shadow-lg"
                />
              </CardContent>
            </Card>

            {/* Разные размеры */}
            <Card>
              <CardHeader>
                <CardTitle>Разные размеры</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-3 gap-4">
                  <div className="text-center">
                    <p className="text-sm mb-2">Маленький</p>
                    <GiftAnimation
                      slug={selectedGift}
                      width={80}
                      height={80}
                      loop={animationSettings.loop}
                      autoplay={animationSettings.autoplay}
                      showBackground={animationSettings.showBackground}
                      showSymbol={animationSettings.showSymbol}
                      className="border rounded"
                    />
                  </div>
                  <div className="text-center">
                    <p className="text-sm mb-2">Средний</p>
                    <GiftAnimation
                      slug={selectedGift}
                      width={120}
                      height={120}
                      loop={animationSettings.loop}
                      autoplay={animationSettings.autoplay}
                      showBackground={animationSettings.showBackground}
                      showSymbol={animationSettings.showSymbol}
                      className="border rounded"
                    />
                  </div>
                  <div className="text-center">
                    <p className="text-sm mb-2">Большой</p>
                    <GiftAnimation
                      slug={selectedGift}
                      width={160}
                      height={160}
                      loop={animationSettings.loop}
                      autoplay={animationSettings.autoplay}
                      showBackground={animationSettings.showBackground}
                      showSymbol={animationSettings.showSymbol}
                      className="border rounded"
                    />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </main>
  )
}
