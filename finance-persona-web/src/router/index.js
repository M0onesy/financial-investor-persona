import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('../views/HomeView.vue'), meta: { title: '金融人格 · 理财 × 投资' } },
  { path: '/quiz', name: 'quiz', component: () => import('../views/QuizView.vue'), meta: { title: '开始测试 · 金融人格' } },
  { path: '/result', name: 'result', component: () => import('../views/ResultView.vue'), meta: { title: '你的金融人格' } },
  { path: '/gallery', name: 'gallery', component: () => import('../views/GalleryView.vue'), meta: { title: '九型人格图鉴' } },
  { path: '/data', name: 'data', component: () => import('../views/DataView.vue'), meta: { title: '数据分析 · 金融人格' } },
  { path: '/method', name: 'method', component: () => import('../views/MethodView.vue'), meta: { title: '方法与模型' } },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior() { return { top: 0 } }
})
router.afterEach((to) => { document.title = to.meta.title || '金融人格' })
export default router
