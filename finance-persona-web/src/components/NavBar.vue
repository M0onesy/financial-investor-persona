<script setup>
import { RouterLink } from 'vue-router'
import { loadMeta, preloadModel } from '../store.js'
const links = [
  { to: '/gallery', label: '人格图鉴' },
  { to: '/data', label: '数据分析' },
  { to: '/method', label: '方法与模型' },
]
function warmQuiz() {
  loadMeta().then(() => preloadModel()).catch(() => {})
}
</script>
<template>
  <header class="nav">
    <div class="container nav-in">
      <RouterLink to="/" class="brand">
        <span class="mark">◆</span><span>金融人格</span>
      </RouterLink>
      <nav class="links">
        <RouterLink v-for="l in links" :key="l.to" :to="l.to" class="lnk">
          <span>{{ l.label }}</span>
        </RouterLink>
        <RouterLink to="/quiz" class="cta" @pointerenter="warmQuiz" @focus="warmQuiz" @touchstart.passive="warmQuiz">开始测试</RouterLink>
      </nav>
    </div>
  </header>
</template>
<style scoped>
.nav{position:sticky;top:0;z-index:50;backdrop-filter:saturate(1.4) blur(10px);
  background:rgba(244,239,227,.82);border-bottom:1px solid var(--line)}
.nav-in{display:flex;align-items:center;justify-content:space-between;height:66px}
.brand{font-family:var(--serif);font-weight:900;font-size:1.18rem;display:flex;align-items:center;gap:.5em;letter-spacing:.02em}
.mark{color:var(--gold);font-size:.78em;transition:transform .4s var(--ease)}
.brand:hover .mark{transform:rotate(135deg)}
.links{display:flex;align-items:center;gap:1.6rem;font-size:.96rem;font-weight:500}

/* 导航链接 + 动画下划线(参考站点的选中提示) */
.lnk{position:relative;color:var(--ink-soft);padding:4px 0;transition:color .25s var(--ease)}
.lnk span{position:relative;display:inline-block;transition:transform .25s var(--ease)}
.lnk::after{content:"";position:absolute;left:0;right:0;bottom:-3px;height:2px;border-radius:2px;
  background:var(--gold);transform:scaleX(0);transform-origin:left;transition:transform .3s var(--ease)}
.lnk:hover{color:var(--ink)}
.lnk:hover span{transform:translateY(-1px)}
.lnk:hover::after{transform:scaleX(1)}
.lnk.router-link-active{color:var(--ink)}
.lnk.router-link-active::after{transform:scaleX(1)}

.cta{padding:.5em 1.2em;border-radius:999px;background:var(--jade);color:#f6f1e6!important;
  transition:transform .25s var(--ease),background .25s,box-shadow .25s}
.cta:hover{background:var(--jade-deep);transform:translateY(-1px);box-shadow:0 6px 16px rgba(27,42,58,.28)}
@media (max-width:600px){
  .links{gap:1rem;font-size:.85rem}
  .lnk:first-child{display:none}
}
</style>
