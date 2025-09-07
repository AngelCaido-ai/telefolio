import { Loader2 } from 'lucide-react'

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg'
  className?: string
}

export function LoadingSpinner({ size = 'md', className = '' }: LoadingSpinnerProps) {
  const sizeClasses = {
    sm: 'h-4 w-4',
    md: 'h-6 w-6',
    lg: 'h-8 w-8'
  }

  return (
    <div className="flex items-center justify-center">
      <div className="relative">
        <div className={`${sizeClasses[size]} border-2 border-gray-200 rounded-full animate-spin`}></div>
        <div className={`${sizeClasses[size]} border-2 border-blue-500 border-t-transparent rounded-full animate-spin absolute top-0 left-0`}></div>
      </div>
    </div>
  )
}
