<script setup lang="ts">
import { computed, ref } from 'vue'
import { GENERATOR_OPTIONS, type GeneratorType, type SeedSource } from '@/types/rng'

const generator = ref<GeneratorType>('lcg')
const seedSource = ref<SeedSource>('clock')
const manualSeed = ref('')
const count = ref(10)
const maxValue = ref(100)
const statusMessage = ref('')

const selectedGenerator = computed(() => {
  return GENERATOR_OPTIONS.find((item) => item.id === generator.value)
})

const selectedGeneratorShort = computed(() => {
  return selectedGenerator.value ? selectedGenerator.value.shortName : generator.value
})

function handleGenerate() {
  // TODO: Połączyć z backendem (POST /lcg, /bbs lub /baserandom) i zapisać wynik w sessionStore
  statusMessage.value = 'API nie jest jeszcze podpięte.'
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
          class="relative inline-flex cursor-pointer select-none items-center rounded border px-3.5 py-1.5 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-neutral-900"
          :class="
            generator === option.id
              ? 'border-neutral-900 bg-neutral-900 text-white'
              : 'border-neutral-300 bg-white text-neutral-900 hover:bg-neutral-100'
          "
        >
          <input
            v-model="generator"
            class="sr-only"
            type="radio"
            name="generator"
            :value="option.id"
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
          class="relative inline-flex cursor-pointer select-none items-center rounded border px-3.5 py-1.5 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-neutral-900"
          :class="
            seedSource === 'clock'
              ? 'border-neutral-900 bg-neutral-900 text-white'
              : 'border-neutral-300 bg-white text-neutral-900 hover:bg-neutral-100'
          "
        >
          <input
            v-model="seedSource"
            class="sr-only"
            type="radio"
            name="seedSource"
            value="clock"
          />
          Zegar
        </label>

        <label
          class="relative inline-flex cursor-pointer select-none items-center rounded border px-3.5 py-1.5 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-neutral-900"
          :class="
            seedSource === 'hardware'
              ? 'border-neutral-900 bg-neutral-900 text-white'
              : 'border-neutral-300 bg-white text-neutral-900 hover:bg-neutral-100'
          "
        >
          <input
            v-model="seedSource"
            class="sr-only"
            type="radio"
            name="seedSource"
            value="hardware"
          />
          Szum ze sprzętu
        </label>

        <label
          class="relative inline-flex cursor-pointer select-none items-center rounded border px-3.5 py-1.5 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-neutral-900"
          :class="
            seedSource === 'manual'
              ? 'border-neutral-900 bg-neutral-900 text-white'
              : 'border-neutral-300 bg-white text-neutral-900 hover:bg-neutral-100'
          "
        >
          <input
            v-model="seedSource"
            class="sr-only"
            type="radio"
            name="seedSource"
            value="manual"
          />
          Własny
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
        class="cursor-pointer rounded border border-neutral-900 bg-neutral-900 px-4 py-2 text-sm font-medium text-white hover:bg-neutral-800"
      >
        Losuj
      </button>
      <span v-if="statusMessage" class="text-sm text-neutral-500" role="status">
        {{ statusMessage }}
      </span>
    </div>
  </form>

  <section class="mt-8 border-t border-neutral-200 pt-6">
    <div class="mb-3 flex flex-wrap items-baseline justify-between gap-3">
      <h2 class="text-base font-semibold">Wynik</h2>
      <span class="font-mono text-xs tabular-nums text-neutral-500">
        {{ selectedGeneratorShort }} · seed: —
      </span>
    </div>
    <div
      class="flex min-h-28 items-center justify-center rounded border border-neutral-200 bg-neutral-50 p-5 text-sm text-neutral-500"
    >
      Brak wylosowanych liczb
    </div>
  </section>
</template>
