import { createRouter, createWebHashHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import QuizView from '../views/QuizView.vue'
import ResultView from '../views/ResultView.vue'
import GalleryView from '../views/GalleryView.vue'
import DataView from '../views/DataView.vue'
import MethodView from '../views/MethodView.vue'

const routes = [
  { path: '/', name: 'home', component: HomeView, meta: { title: '金融人格 · 理财 × 投资' } },
  { path: '/quiz', name: 'quiz', component: QuizView, meta: { title: '开始测试 · 金融人格' } },
  { path: '/result', name: 'result', component: ResultView, meta: { title: '你的金融人格' } },
  { path: '/gallery', name: 'gallery', component: GalleryView, meta: { title: '九型人格图鉴' } },
  { path: '/data', name: 'data', component: DataView, meta: { title: '数据分析 · 金融人格' } },
  { path: '/method', name: 'method', component: MethodView, meta: { title: '方法与模型' } },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior() { return { top: 0 } }
})
router.afterEach((to) => { document.title = to.meta.title || '金融人格' })
export default router
