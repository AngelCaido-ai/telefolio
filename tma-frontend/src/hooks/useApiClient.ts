'use client'

import { useEffect } from 'react'
import { apiClient } from '@/lib/api'
import { useTelegramAuth } from './useTelegramAuth'

export function useApiClient() {
  const { initData } = useTelegramAuth()

  useEffect(() => {
    if (initData) {
      apiClient.setInitData(initData)
    }
  }, [initData])

  return apiClient
}
