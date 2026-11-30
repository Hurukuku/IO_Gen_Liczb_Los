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
}

export const GENERATOR_OPTIONS: readonly GeneratorOption[] = [
  {
    id: 'lcg',
    name: 'LCG (Linear Congruential Generator)',
    shortName: 'LCG',
    description: 'Liniowy generator kongruencyjny',
  },
  {
    id: 'bbs',
    name: 'BBS (Blum Blum Shub)',
    shortName: 'BBS',
    description: 'Kryptograficzny generator pseudolosowy',
  },
  {
    id: 'baserandom',
    name: 'Wbudowany generator (Base Random)',
    shortName: 'Base Random',
    description: 'Standardowy generator języka Python (random / Mersenne Twister)',
  },
]
