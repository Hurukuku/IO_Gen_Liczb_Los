<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <header class="border-b border-neutral-200">
    <div
      class="mx-auto flex max-w-[780px] flex-wrap items-center justify-between gap-3 px-5 py-3.5"
    >
      <RouterLink to="/" class="text-sm font-semibold text-neutral-900">
        Generator liczb losowych
      </RouterLink>
      <nav class="flex flex-wrap gap-4.5" aria-label="Nawigacja">
        <RouterLink
          to="/"
          class="text-sm text-neutral-500 hover:text-neutral-900 [&.router-link-exact-active]:font-medium [&.router-link-exact-active]:text-neutral-900 [&.router-link-exact-active]:underline [&.router-link-exact-active]:underline-offset-4"
        >
          Generator
        </RouterLink>
        <RouterLink
          to="/stats/local"
          class="text-sm text-neutral-500 hover:text-neutral-900 [&.router-link-exact-active]:font-medium [&.router-link-exact-active]:text-neutral-900 [&.router-link-exact-active]:underline [&.router-link-exact-active]:underline-offset-4"
        >
          Statystyki lokalne
        </RouterLink>
        <RouterLink
          to="/stats/global"
          class="text-sm text-neutral-500 hover:text-neutral-900 [&.router-link-exact-active]:font-medium [&.router-link-exact-active]:text-neutral-900 [&.router-link-exact-active]:underline [&.router-link-exact-active]:underline-offset-4"
        >
          Statystyki globalne
        </RouterLink>
        <RouterLink
          to="/comparison"
          class="text-sm text-neutral-500 hover:text-neutral-900 [&.router-link-exact-active]:font-medium [&.router-link-exact-active]:text-neutral-900 [&.router-link-exact-active]:underline [&.router-link-exact-active]:underline-offset-4"
        >
          Porównanie
        </RouterLink>
      </nav>
    </div>
  </header>

  <main class="mx-auto max-w-[780px] px-5 pt-8 pb-14">
    <RouterView />
  </main>
</template>
