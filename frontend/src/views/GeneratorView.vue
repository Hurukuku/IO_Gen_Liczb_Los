<script setup lang="ts">
import { computed, ref } from 'vue'
import { ApiError, generateNumbers, type GenerateApiRequest } from '@/api'
import { useSessionStore } from '@/stores/session'
import {
  GENERATOR_OPTIONS,
  SEED_SOURCE_OPTIONS,
  type GeneratorType,
  type SeedSource,
} from '@/types/rng'

const sessionStore = useSessionStore()

const generator = ref<GeneratorType>('lcg')
const seedSource = ref<SeedSource>('clock')
const manualSeed = ref('')
const count = ref(10)
const maxValue = ref(100)
const isLoading = ref(false)
const statusMessage = ref('')
const errorMessage = ref('')

const selectedGenerator = computed(() => {
  return GENERATOR_OPTIONS.find((item) => item.id === generator.value)
})

const selectedGeneratorShort = computed(() => {
  return selectedGenerator.value ? selectedGenerator.value.shortName : generator.value
})

const selectedSeedSource = computed(() => {
  return SEED_SOURCE_OPTIONS.find((item) => item.id === seedSource.value)
})

const canSubmit = computed(() => {
  return (
    !isLoading.value &&
    Boolean(selectedGenerator.value?.enabled) &&
    Boolean(selectedSeedSource.value?.enabled)
  )
})

const lastDraw = computed(() => sessionStore.lastDraw)

const lastDrawGeneratorShort = computed(() => {
  const draw = lastDraw.value
  if (!draw) {
    return selectedGeneratorShort.value
  }
  return GENERATOR_OPTIONS.find((item) => item.id === draw.generator)?.shortName ?? draw.generator
})

function createRecordId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

async function handleGenerate() {
  errorMessage.value = ''
  statusMessage.value = ''

  if (!canSubmit.value) {
    return
  }

  if (!Number.isInteger(count.value) || count.value < 1 || count.value > 10_000) {
    errorMessage.value = 'Ilość musi być liczbą całkowitą z zakresu od 1 do 10 000.'
    return
  }

  if (!Number.isInteger(maxValue.value) || maxValue.value < 1 || maxValue.value > 1_000_000) {
    errorMessage.value = 'Maksymalna wartość musi być liczbą całkowitą z zakresu od 1 do 1 000 000.'
    return
  }

  const payload: GenerateApiRequest = {
    count: count.value,
    max_value: maxValue.value,
  }

  if (seedSource.value === 'manual') {
    const trimmedSeed = String(manualSeed.value ?? '').trim()
    if (
      !trimmedSeed ||
      !/^-?\d+$/.test(trimmedSeed) ||
      !Number.isSafeInteger(Number(trimmedSeed))
    ) {
      errorMessage.value = 'Podaj poprawną liczbę całkowitą jako seed.'
      return
    }
    payload.seed = Number(trimmedSeed)
  }

  isLoading.value = true
  try {
    const response = await generateNumbers(generator.value, payload)
    sessionStore.addDraw({
      id: createRecordId(),
      timestamp: new Date().toISOString(),
      generator: generator.value,
      seedSource: seedSource.value,
      seed: response.seed,
      count: payload.count,
      maxValue: payload.max_value,
      numbers: response.numbers,
    })
  } catch (err) {
    errorMessage.value =
      err instanceof ApiError || err instanceof Error
        ? err.message
        : 'Wystąpił nieoczekiwany błąd podczas losowania.'
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <h1 class="mb-6 text-2xl font-semibold tracking-tight">Generator</h1>

  <form class="space-y-4" @submit.prevent="handleGenerate">
    <div>
      <span class="mb-1.5 block text-xs font-medium text-neutral-500">Algorytm</span>
      <div class="flex flex-wrap gap-2">
        <label
          v-for="option in GENERATOR_OPTIONS"
          :key="option.id"
          class="relative inline-flex select-none items-center rounded border px-3.5 py-1.5 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-neutral-900"
          :class="
            !option.enabled
              ? 'cursor-not-allowed border-neutral-200 bg-neutral-100 text-neutral-400'
              : generator === option.id
                ? 'cursor-pointer border-neutral-900 bg-neutral-900 text-white'
                : 'cursor-pointer border-neutral-300 bg-white text-neutral-900 hover:bg-neutral-100'
          "
          :aria-disabled="!option.enabled"
          :title="!option.enabled ? 'Generator niedostępny w API' : undefined"
        >
          <input
            v-model="generator"
            class="sr-only"
            type="radio"
            name="generator"
            :value="option.id"
            :disabled="!option.enabled"
          />
          {{ option.shortName }}
        </label>
      </div>
      <span v-if="selectedGenerator" class="mt-1.5 block text-xs text-neutral-500">
        {{ selectedGenerator.name }} — {{ selectedGenerator.description }}
      </span>
    </div>

    <div>
      <span class="mb-1.5 block text-xs font-medium text-neutral-500">Źródło ziarna</span>
      <div class="flex flex-wrap gap-2">
        <label
          v-for="option in SEED_SOURCE_OPTIONS"
          :key="option.id"
          class="relative inline-flex select-none items-center rounded border px-3.5 py-1.5 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-neutral-900"
          :class="
            !option.enabled
              ? 'cursor-not-allowed border-neutral-200 bg-neutral-100 text-neutral-400'
              : seedSource === option.id
                ? 'cursor-pointer border-neutral-900 bg-neutral-900 text-white'
                : 'cursor-pointer border-neutral-300 bg-white text-neutral-900 hover:bg-neutral-100'
          "
          :aria-disabled="!option.enabled"
          :title="option.unavailableReason"
        >
          <input
            v-model="seedSource"
            class="sr-only"
            type="radio"
            name="seedSource"
            :value="option.id"
            :disabled="!option.enabled"
          />
          {{ option.label }}
        </label>
      </div>
    </div>

    <div
      v-if="seedSource === 'hardware'"
      class="flex items-center justify-between gap-3 rounded border border-neutral-200 bg-neutral-50 px-3.5 py-3 text-sm"
    >
      <span class="text-neutral-500">Kamera / mikrofon</span>
      <button
        type="button"
        class="rounded border border-neutral-300 bg-white px-3.5 py-1.5 text-sm font-medium text-neutral-900 disabled:cursor-not-allowed disabled:opacity-40"
        disabled
      >
        Zbierz szum
      </button>
    </div>

    <div v-if="seedSource === 'manual'">
      <label for="manual-seed" class="mb-1.5 block text-xs font-medium text-neutral-500">
        Seed
      </label>
      <input
        id="manual-seed"
        v-model="manualSeed"
        class="w-full rounded border border-neutral-300 bg-white px-2.5 py-2 font-mono text-sm tabular-nums text-neutral-900 focus:border-neutral-900 focus:outline-none"
        type="number"
        placeholder="np. 123456"
      />
    </div>

    <div class="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
      <div>
        <label for="draw-count" class="mb-1.5 block text-xs font-medium text-neutral-500">
          Ilość
        </label>
        <input
          id="draw-count"
          v-model.number="count"
          class="w-full rounded border border-neutral-300 bg-white px-2.5 py-2 font-mono text-sm tabular-nums text-neutral-900 focus:border-neutral-900 focus:outline-none"
          type="number"
          min="1"
          max="10000"
        />
      </div>

      <div>
        <label for="max-value" class="mb-1.5 block text-xs font-medium text-neutral-500">
          Maks. wartość
        </label>
        <input
          id="max-value"
          v-model.number="maxValue"
          class="w-full rounded border border-neutral-300 bg-white px-2.5 py-2 font-mono text-sm tabular-nums text-neutral-900 focus:border-neutral-900 focus:outline-none"
          type="number"
          min="1"
          max="1000000"
        />
      </div>
    </div>

    <div class="flex items-center gap-3.5 pt-1">
      <button
        type="submit"
        class="cursor-pointer rounded border border-neutral-900 bg-neutral-900 px-4 py-2 text-sm font-medium text-white hover:bg-neutral-800 disabled:cursor-not-allowed disabled:opacity-40"
        :disabled="!canSubmit"
      >
        {{ isLoading ? 'Losowanie...' : 'Losuj' }}
      </button>
      <span v-if="errorMessage" class="text-sm text-red-600" role="alert">
        {{ errorMessage }}
      </span>
      <span v-else-if="statusMessage" class="text-sm text-neutral-500" role="status">
        {{ statusMessage }}
      </span>
    </div>
  </form>

  <section class="mt-8 border-t border-neutral-200 pt-6">
    <div class="mb-3 flex flex-wrap items-baseline justify-between gap-3">
      <h2 class="text-base font-semibold">Wynik</h2>
      <span v-if="lastDraw" class="font-mono text-xs tabular-nums text-neutral-500">
        {{ lastDrawGeneratorShort }} · seed: {{ lastDraw.seed ?? '—' }} ·
        {{ lastDraw.numbers.length }} szt. (0–{{ lastDraw.maxValue }})
      </span>
      <span v-else class="font-mono text-xs tabular-nums text-neutral-500">
        {{ selectedGeneratorShort }} · seed: —
      </span>
    </div>
    <div
      v-if="lastDraw && lastDraw.numbers.length > 0"
      class="max-h-72 overflow-y-auto rounded border border-neutral-200 bg-neutral-50 p-4 font-mono text-sm leading-relaxed tabular-nums text-neutral-900"
    >
      {{ lastDraw.numbers.join(', ') }}
    </div>
    <div
      v-else
      class="flex min-h-28 items-center justify-center rounded border border-neutral-200 bg-neutral-50 p-5 text-sm text-neutral-500"
    >
      Brak wylosowanych liczb
    </div>
  </section>
</template>
