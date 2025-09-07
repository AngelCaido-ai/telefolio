'use client'

import { StellarRocketGift } from './GiftAnimation'

interface CloverPinAnimationProps {
  className?: string
}

export function CloverPinAnimation({ className = '' }: CloverPinAnimationProps) {
  return (
    <div className={className}>
      <StellarRocketGift className="w-full h-auto" />
    </div>
  )
}

