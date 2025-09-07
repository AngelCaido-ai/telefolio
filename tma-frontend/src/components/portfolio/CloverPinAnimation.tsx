'use client'

import { GiftAnimation } from './GiftAnimation'

interface CloverPinAnimationProps {
  className?: string
  slug?: string
}

export function CloverPinAnimation({ className = '', slug = '' }: CloverPinAnimationProps) {
  return (
    <div className={`${className} flex items-center justify-center`}>
      <GiftAnimation 
        slug={slug}
        size={120}
        className="rounded-lg shadow-lg"
      />
    </div>
  )
}

