import { createRouter, createWebHashHistory } from 'vue-router'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', redirect: '/portfolio' },
    { path: '/portfolio', name: 'portfolio', component: () => import('./views/PortfolioView.vue') },
    { path: '/transactions', name: 'transactions', component: () => import('./views/TransactionsView.vue') },
    { path: '/ai', name: 'ai', component: () => import('./views/AIView.vue') },
    { path: '/settings', name: 'settings', component: () => import('./views/SettingsView.vue') },
  ],
})

export default router
