import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

import Dashboard from '../views/Dashboard.vue'
import Pipelines from '../views/Pipelines.vue'
import QualityRules from '../views/QualityRules.vue'
import Contracts from '../views/Contracts.vue'
import Lineage from '../views/Lineage.vue'
import Variance from '../views/Variance.vue'

const routes: RouteRecordRaw[] = [
  { path: '/', name: 'Dashboard', component: Dashboard },
  { path: '/pipelines', name: 'Pipelines', component: Pipelines },
  { path: '/quality', name: 'QualityRules', component: QualityRules },
  { path: '/contracts', name: 'Contracts', component: Contracts },
  { path: '/lineage', name: 'Lineage', component: Lineage },
  { path: '/variance', name: 'Variance', component: Variance },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
