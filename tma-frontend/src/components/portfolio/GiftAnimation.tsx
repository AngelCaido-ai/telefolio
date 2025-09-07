'use client'

import { useEffect, useRef, useState } from 'react'
import { apiClient } from '@/lib/api'

interface GiftAnimationProps {
  slug: string
  className?: string
  size?: number
  loop?: boolean
  autoplay?: boolean
}

interface GiftMetadata {
  background?: string
  symbol?: string
  icon?: string
  lottie_url?: string
  animation_url?: string
  lottie_data?: any
}

export function GiftAnimation({ 
  slug, 
  className = '', 
  size = 280, 
  loop = true, 
  autoplay = true 
}: GiftAnimationProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [metadata, setMetadata] = useState<GiftMetadata | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadMetadata = async () => {
      try {
        setLoading(true)
        
        // Если slug пустой, сразу показываем fallback
        if (!slug || slug.trim() === '') {
          setError('No gift animation available')
          setLoading(false)
          return
        }
        
        const response = await apiClient.getGiftMetadata(slug.toLowerCase())
        if (response.success) {
          setMetadata(response.data)
        } else {
          throw new Error('Failed to load gift metadata')
        }
      } catch (err) {
        console.error('Error loading gift metadata:', err)
        setError('Failed to load gift animation')
      } finally {
        setLoading(false)
      }
    }

    loadMetadata()
  }, [slug])

  useEffect(() => {
    if (!metadata || !containerRef.current) return

    // Динамически загружаем lottie-web
    const loadLottie = async () => {
      try {
        const lottie = (await import('lottie-web')).default
        
        // Если есть данные анимации напрямую, используем их
        if (metadata.lottie_data) {
          const animation = lottie.loadAnimation({
            container: containerRef.current!,
            renderer: 'svg',
            loop,
            autoplay,
            animationData: metadata.lottie_data,
          })
          return () => animation.destroy()
        }
        
        // Иначе пробуем загрузить по URL
        const animationUrl = metadata.lottie_url || metadata.animation_url
        if (animationUrl) {
          const animation = lottie.loadAnimation({
            container: containerRef.current!,
            renderer: 'svg',
            loop,
            autoplay,
            path: animationUrl,
          })
          return () => animation.destroy()
        }
        
        console.warn('No animation data or URL found in metadata')
      } catch (err) {
        console.error('Error loading Lottie animation:', err)
        setError('Failed to load animation')
      }
    }

    const cleanup = loadLottie()
    return () => {
      cleanup?.then(cleanupFn => cleanupFn?.())
    }
  }, [metadata, loop, autoplay])

  if (loading) {
    return (
      <div 
        className={`${className} flex items-center justify-center bg-gray-100 rounded-lg`}
        style={{ width: size, height: size }}
      >
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
      </div>
    )
  }

  if (error || !metadata) {
    return (
      <div 
        className={`${className} flex items-center justify-center bg-gray-100 rounded-lg`}
        style={{ width: size, height: size }}
      >
        <div className="text-4xl">🎁</div>
      </div>
    )
  }

  return (
    <div 
      className={`${className} relative overflow-hidden rounded-lg`}
      style={{ width: size, height: size }}
    >
      {/* Фон */}
      {metadata.background && (
        <img
          src={metadata.background}
          alt="Gift background"
          className="absolute inset-0 w-full h-full object-cover"
        />
      )}
      
      {/* Символ/иконка */}
      {(metadata.symbol || metadata.icon) && (
        <img
          src={metadata.symbol || metadata.icon}
          alt="Gift symbol"
          className="absolute top-2 left-2 w-12 h-12 object-contain"
        />
      )}
      
      {/* Lottie анимация */}
      <div
        ref={containerRef}
        className="absolute inset-0 w-full h-full"
      />
    </div>
  )
}
