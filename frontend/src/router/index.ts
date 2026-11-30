import { createRouter, createWebHistory } from 'vue-router'
import GeneratorView from '@/views/GeneratorView.vue'
import LocalStatsView from '@/views/LocalStatsView.vue'
import GlobalStatsView from '@/views/GlobalStatsView.vue'
import ComparisonView from '@/views/ComparisonView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'generator',
      component: GeneratorView,
    },
    {
      path: '/stats/local',
      name: 'stats-local',
      component: LocalStatsView,
    },
    {
      path: '/stats/global',
      name: 'stats-global',
      component: GlobalStatsView,
    },
    {
      path: '/comparison',
      name: 'comparison',
      component: ComparisonView,
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

export default router
