<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import NavBar from './components/NavBar.vue'
import AppFooter from './components/AppFooter.vue'
import { loadMeta } from './store.js'
const progress = ref(0)
function onScroll(){
  const h = document.documentElement
  const max = h.scrollHeight - h.clientHeight
  progress.value = max > 0 ? (h.scrollTop / max) * 100 : 0
}
function warmMeta() {
  loadMeta().catch(() => {})
}
function runWhenIdle(fn) {
  if ('requestIdleCallback' in window) window.requestIdleCallback(fn, { timeout: 1500 })
  else window.setTimeout(fn, 600)
}
onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
  runWhenIdle(warmMeta)
})
onUnmounted(() => window.removeEventListener('scroll', onScroll))
</script>
<template>
  <div class="scroll-progress" :style="{ width: progress + '%' }"></div>
  <NavBar />
  <RouterView v-slot="{ Component }">
    <transition name="page" mode="out-in"><component :is="Component" /></transition>
  </RouterView>
  <AppFooter />
</template>
<style scoped>
.scroll-progress{position:fixed;top:0;left:0;height:3px;z-index:100;background:var(--grad-gold);
  box-shadow:0 0 12px rgba(199,154,58,.6);transition:width .1s linear;border-radius:0 2px 2px 0}
</style>
