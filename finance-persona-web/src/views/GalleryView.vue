<script setup>
import { ref, computed, onMounted } from 'vue'
import { store, loadModel } from '../store.js'
import PersonaEmblem from '../components/PersonaEmblem.vue'

const ready = ref(false)
const open = ref(null)
const litOrder = ['高','中','低']; const riskOrder = ['进取','平衡','保守']
const cells = computed(() => {
  if(!store.model) return []
  const g=store.model.persona_grid, out=[]
  for(const lit of litOrder) for(const risk of riskOrder){ const p=g[`${lit}|${risk}`]; if(p) out.push({...p,lit,risk}) }
  return out
})
onMounted(async () => { await loadModel(); ready.value = true })
</script>

<template>
  <main class="gallery">
    <div class="container">
      <header class="g-head rise">
        <p class="eyebrow center">素养 × 风险 · 3 × 3</p>
        <h1>九型<span class="gold-text">金融人格</span>图鉴</h1>
        <p class="muted">金融素养(懂不懂)与风险偏好(敢不敢)两两交叉,得到九种人格。点开任意一张看完整画像。</p>
      </header>

      <div v-if="ready" class="g-grid">
        <article v-for="(p,i) in cells" :key="p.name_cn"
          class="g-card rise" :class="{ open: open===p.name_cn }"
          :style="{ '--accent':p.color, animationDelay:(i*0.05)+'s' }"
          @click="open = open===p.name_cn ? null : p.name_cn">
          <span class="g-bar"></span>
          <div class="g-emblem"><div class="g-ring"></div><PersonaEmblem :emblem="p.emblem" :color="p.color" :size="56" /></div>
          <h3 class="g-name">{{ p.name_cn }}</h3>
          <p class="g-en">{{ p.name_en }}</p>
          <p class="g-meta">素养 {{ p.lit }} · 风险 {{ p.risk }}</p>
          <p class="g-tag">{{ p.tagline }}</p>
          <transition name="exp"><p v-if="open===p.name_cn" class="g-long">{{ p.long }}</p></transition>
          <span class="g-more">{{ open===p.name_cn ? '收起 ▲' : '展开全部 ▼' }}</span>
        </article>
      </div>
      <div v-else class="state"><div class="spinner"></div></div>
    </div>
  </main>
</template>

<style scoped>
.gallery{padding:52px 0 20px}
.center{display:flex;justify-content:center}
.g-head{text-align:center;max-width:62ch;margin:0 auto 40px}
.g-head h1{font-size:clamp(2rem,4.6vw,2.9rem);margin:8px 0 14px}
.g-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.g-card{position:relative;padding:28px 26px 36px;border-radius:var(--r-lg);cursor:pointer;overflow:hidden;
  background:linear-gradient(160deg,color-mix(in srgb,var(--accent) 9%,var(--card)),var(--card));
  border:1px solid color-mix(in srgb,var(--accent) 20%,var(--line));box-shadow:var(--shadow);
  transition:transform .3s var(--ease),box-shadow .3s var(--ease)}
.g-card:hover{transform:translateY(-6px);box-shadow:0 24px 60px color-mix(in srgb,var(--accent) 24%,rgba(19,32,46,.16))}
.g-bar{position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,var(--accent),color-mix(in srgb,var(--accent) 40%,var(--gold-2)))}
.g-emblem{position:relative;width:90px;height:90px;display:grid;place-items:center;border-radius:50%;margin-bottom:14px;
  background:radial-gradient(circle at 36% 30%,#fff,color-mix(in srgb,var(--accent) 8%,#fff));box-shadow:var(--shadow-sm)}
.g-ring{position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 0deg,#e9d089,var(--accent),#9a6c22,var(--accent),#e9d089);
  -webkit-mask:radial-gradient(farthest-side,transparent calc(100% - 2.5px),#000 calc(100% - 1.5px));mask:radial-gradient(farthest-side,transparent calc(100% - 2.5px),#000 calc(100% - 1.5px));opacity:.55}
.g-card:hover .g-ring{opacity:.9}
.g-name{font-size:1.42rem;color:var(--accent)}
.g-en{font-family:var(--display);font-style:italic;color:var(--ink-soft);font-size:.95rem;margin-top:2px}
.g-meta{font-size:.82rem;font-weight:600;color:var(--accent);margin-top:10px;letter-spacing:.02em}
.g-tag{font-size:1rem;margin-top:8px;color:var(--ink)}
.g-long{font-size:.94rem;line-height:1.8;color:var(--ink-soft);margin-top:12px;
  border-top:1px dashed color-mix(in srgb,var(--accent) 30%,var(--line));padding-top:12px}
.g-more{position:absolute;right:18px;bottom:13px;font-size:.78rem;font-weight:600;color:var(--accent);opacity:.75}

.exp-enter-active,.exp-leave-active{transition:all .35s var(--ease);overflow:hidden}
.exp-enter-from,.exp-leave-to{opacity:0;max-height:0;margin-top:0;padding-top:0}
.exp-enter-to,.exp-leave-from{max-height:360px}

.state{display:grid;place-items:center;padding:80px 0}
.spinner{width:40px;height:40px;border:4px solid var(--paper-2);border-top-color:var(--gold);border-radius:50%;animation:spin 1s linear infinite}

@media (max-width:820px){.g-grid{grid-template-columns:1fr 1fr}}
@media (max-width:540px){.g-grid{grid-template-columns:1fr}}
</style>
