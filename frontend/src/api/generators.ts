import { GENERATOR_OPTIONS, type GeneratorType } from '@/types/rng'
import { ApiError, apiClient } from './client'

export interface GenerateApiRequest {
  seed?: number
  count: number
  max_value: number
}

export interface GenerateApiResponse {
  seed: number
  numbers: number[]
}

export function generateNumbers(
  generator: GeneratorType,
  payload: GenerateApiRequest,
  signal?: AbortSignal,
): Promise<GenerateApiResponse> {
  const option = GENERATOR_OPTIONS.find((item) => item.id === generator)

  if (!option || !option.enabled || !option.endpoint) {
    throw new ApiError(
      `Generator "${generator}" nie jest jeszcze dostępny w API.`,
      501,
      'Not Implemented',
    )
  }

  return apiClient.post<GenerateApiResponse>(option.endpoint, payload, { signal })
}

export function checkApiHealth(signal?: AbortSignal): Promise<string> {
  return apiClient.get<string>('/helloworld', { signal })
}
