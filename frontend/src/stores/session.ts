import { ref } from 'vue'
import { defineStore } from 'pinia'
import type { SessionDrawRecord } from '@/types/rng'

export const useSessionStore = defineStore('session', () => {
  // TODO: Zapisywać historię losowań z bieżącej sesji oraz synchronizować z API sesji
  const draws = ref<SessionDrawRecord[]>([])
  const lastDraw = ref<SessionDrawRecord | null>(null)

  function addDraw(record: SessionDrawRecord) {
    draws.value.push(record)
    lastDraw.value = record
  }

  function clearSession() {
    // TODO: Dodać czyszczenie danych sesji również po stronie backendu, jeśli będzie potrzebne
    draws.value = []
    lastDraw.value = null
  }

  return {
    draws,
    lastDraw,
    addDraw,
    clearSession,
  }
})
