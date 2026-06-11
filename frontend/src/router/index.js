import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user.js'

const routes = [
  { path: '/login', component: () => import('../views/Login.vue'), meta: { public: true } },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', component: () => import('../views/Dashboard.vue') },
      { path: 'warehouse', component: () => import('../views/Warehouse.vue') },
      { path: 'skus', component: () => import('../views/SKUs.vue') },
      { path: 'inventory', component: () => import('../views/Inventory.vue') },
      { path: 'inbound', component: () => import('../views/Inbound.vue') },
      { path: 'outbound', component: () => import('../views/Outbound.vue') },
      { path: 'picking', component: () => import('../views/Picking.vue') },
      { path: 'cycle-count', component: () => import('../views/CycleCount.vue') },
      { path: 'cycle-count/:id', component: () => import('../views/CycleCountDetail.vue') },
      { path: 'users', component: () => import('../views/Users.vue') },
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const store = useUserStore()
  if (!to.meta.public && !store.isLoggedIn) {
    return '/login'
  }
})

export default router
