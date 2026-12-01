export type GeneratorType = 'lcg' | 'bbs' | 'baserandom'

export type SeedSource = 'clock' | 'hardware' | 'manual'

export interface GenerateParams {
  generator: GeneratorType
  seedSource: SeedSource
  manualSeed: string
  count: number
  maxValue: number
}

export interface SessionDrawRecord {
  id: string
  timestamp: string
  generator: GeneratorType
  seedSource: SeedSource
  seed: number | null
  count: number
  maxValue: number
  numbers: number[]
}

export interface GeneratorOption {
  id: GeneratorType
  name: string
  shortName: string
  description: string
  endpoint: string | null
  enabled: boolean
}

export const GENERATOR_OPTIONS: readonly GeneratorOption[] = [
  {
    id: 'lcg',
    name: 'LCG (Linear Congruential Generator)',
    shortName: 'LCG',
    description: 'Liniowy generator kongruencyjny',
    endpoint: '/lcg',
    enabled: true,
  },
  {
    id: 'bbs',
    name: 'BBS (Blum Blum Shub)',
    shortName: 'BBS',
    description: 'Kryptograficzny generator pseudolosowy',
    endpoint: '/bbs',
    enabled: true,
  },
  {
    id: 'baserandom',
    name: 'Wbudowany generator (Base Random)',
    shortName: 'Base Random',
    description: 'Standardowy generator języka Python (random / Mersenne Twister)',
    endpoint: '/baserandom',
    enabled: true,
  },
]

export interface SeedSourceOption {
  id: SeedSource
  label: string
  enabled: boolean
  unavailableReason?: string
}

export const SEED_SOURCE_OPTIONS: readonly SeedSourceOption[] = [
  {
    id: 'clock',
    label: 'Zegar',
    enabled: true,
  },
  {
    id: 'hardware',
    label: 'Szum ze sprzętu',
    enabled: false,
    unavailableReason: 'Brak obsługi szumu sprzętowego w API',
  },
  {
    id: 'manual',
    label: 'Własny',
    enabled: true,
  },
]
