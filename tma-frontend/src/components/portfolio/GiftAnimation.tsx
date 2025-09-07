'use client'

import { useEffect, useRef } from 'react'
import lottie, { AnimationItem } from 'lottie-web'

interface GiftAnimationProps {
  slug: string
  width?: number
  height?: number
  loop?: boolean
  autoplay?: boolean
  showBackground?: boolean
  showSymbol?: boolean
  className?: string
}

// Моковые данные анимаций (в реальном приложении это должно приходить с API)
const mockAnimations: Record<string, any> = {
  'stellarrocket-111': {
    v: '5.7.4',
    fr: 30,
    ip: 0,
    op: 90,
    w: 200,
    h: 200,
    nm: 'Stellar Rocket',
    ddd: 0,
    assets: [],
    layers: [
      {
        ddd: 0,
        ind: 1,
        ty: 4,
        nm: 'Rocket',
        sr: 1,
        ks: {
          o: { a: 0, k: 100 },
          r: { a: 0, k: 0 },
          p: { a: 0, k: [100, 100, 0] },
          a: { a: 0, k: [0, 0, 0] },
          s: { a: 0, k: [100, 100, 100] }
        },
        ao: 0,
        shapes: [
          {
            ty: 'gr',
            it: [
              {
                d: 1,
                ty: 'el',
                s: { a: 0, k: [40, 40] },
                p: { a: 0, k: [0, 0] }
              },
              {
                ty: 'fl',
                c: { a: 0, k: [0.2, 0.6, 1, 1] }
              }
            ]
          }
        ],
        ip: 0,
        op: 90,
        st: 0,
        bm: 0
      }
    ],
    markers: []
  },
  'cloverpin-111': {
    v: '5.7.4',
    fr: 30,
    ip: 0,
    op: 60,
    w: 200,
    h: 200,
    nm: 'Clover Pin',
    ddd: 0,
    assets: [],
    layers: [
      {
        ddd: 0,
        ind: 1,
        ty: 4,
        nm: 'Clover',
        sr: 1,
        ks: {
          o: { a: 0, k: 100 },
          r: { a: 0, k: 0 },
          p: { a: 0, k: [100, 100, 0] },
          a: { a: 0, k: [0, 0, 0] },
          s: { a: 0, k: [100, 100, 100] }
        },
        ao: 0,
        shapes: [
          {
            ty: 'gr',
            it: [
              {
                d: 1,
                ty: 'el',
                s: { a: 0, k: [30, 30] },
                p: { a: 0, k: [0, 0] }
              },
              {
                ty: 'fl',
                c: { a: 0, k: [0.2, 0.8, 0.2, 1] }
              }
            ]
          }
        ],
        ip: 0,
        op: 60,
        st: 0,
        bm: 0
      }
    ],
    markers: []
  },
  'star-1': {
    v: '5.7.4',
    fr: 30,
    ip: 0,
    op: 45,
    w: 200,
    h: 200,
    nm: 'Star',
    ddd: 0,
    assets: [],
    layers: [
      {
        ddd: 0,
        ind: 1,
        ty: 4,
        nm: 'Star',
        sr: 1,
        ks: {
          o: { a: 0, k: 100 },
          r: { a: 0, k: 0 },
          p: { a: 0, k: [100, 100, 0] },
          a: { a: 0, k: [0, 0, 0] },
          s: { a: 0, k: [100, 100, 100] }
        },
        ao: 0,
        shapes: [
          {
            ty: 'gr',
            it: [
              {
                d: 1,
                ty: 'sr',
                s: { a: 0, k: [25, 25] },
                p: { a: 0, k: [0, 0] },
                r: { a: 0, k: 0 },
                sy: 1,
                pt: { a: 0, k: 5 }
              },
              {
                ty: 'fl',
                c: { a: 0, k: [1, 0.8, 0, 1] }
              }
            ]
          }
        ],
        ip: 0,
        op: 45,
        st: 0,
        bm: 0
      }
    ],
    markers: []
  }
}

export function GiftAnimation({
  slug,
  width = 200,
  height = 200,
  loop = true,
  autoplay = true,
  showBackground = false,
  showSymbol = true,
  className = ''
}: GiftAnimationProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const animationRef = useRef<AnimationItem | null>(null)

  useEffect(() => {
    if (!containerRef.current) return

    // Очищаем предыдущую анимацию
    if (animationRef.current) {
      animationRef.current.destroy()
    }

    // Получаем данные анимации
    const animationData = mockAnimations[slug] || mockAnimations['stellarrocket-111']

    // Создаем новую анимацию
    animationRef.current = lottie.loadAnimation({
      container: containerRef.current,
      renderer: 'svg',
      loop,
      autoplay,
      animationData
    })

    return () => {
      if (animationRef.current) {
        animationRef.current.destroy()
      }
    }
  }, [slug, loop, autoplay])

  return (
    <div className={`relative ${className}`}>
      {showBackground && (
        <div 
          className="absolute inset-0 rounded-lg bg-gradient-to-br from-blue-100 to-purple-100"
          style={{ width, height }}
        />
      )}
      <div
        ref={containerRef}
        style={{ width, height }}
        className="relative z-10"
      />
      {showSymbol && (
        <div className="absolute top-1 right-1 text-xs bg-white/80 rounded px-1 py-0.5 font-mono">
          {slug}
        </div>
      )}
    </div>
  )
}

// Экспорт для CloverPinAnimation
export function StellarRocketGift({ className = '' }: { className?: string }) {
  return (
    <GiftAnimation
      slug="stellarrocket-111"
      width={80}
      height={80}
      loop={true}
      autoplay={true}
      showBackground={true}
      showSymbol={false}
      className={className}
    />
  )
}
