<script setup>
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { store, resetQuiz, loadMeta } from '../store.js'
import PersonaEmblem from '../components/PersonaEmblem.vue'
import ScoreMeter from '../components/ScoreMeter.vue'
import { disclaimer } from '../data/content.js'

const router = useRouter()
const r = computed(() => store.result)
const persona = computed(() => r.value?.persona)
onMounted(() => {
  if (!store.result) router.replace('/quiz')
  else loadMeta().catch(() => {})
})

const litRows = computed(() => bars(r.value?.lit))
const riskRows = computed(() => bars(r.value?.risk))
function bars(t){ if(!t) return []
  return t.classes.map((c,i)=>({name:c,pct:Math.round(t.probs[i]*100),top:c===t.label})).sort((a,b)=>b.pct-a.pct) }
const resLevel = computed(() => store.meta?.resilience_levels?.[r.value?.res?.label] || { label:r.value?.res?.label, desc:'' })

function retake(){ resetQuiz(); router.push('/quiz') }
async function copyResult(){
  const t=`我的金融人格是「${persona.value.name_cn} ${persona.value.name_en}」— 素养:${r.value.lit.label}，风险:${r.value.risk.label}，财务韧性:${r.value.resilienceScore}/100。`
  try{ await navigator.clipboard.writeText(t); alert('结果已复制 ✓') }catch{ alert(t) }
}
</script>

<template>
  <main class="result" v-if="r" :style="{ '--accent': persona.color }">
    <div class="container">
      <p class="eyebrow center rise">你的金融人格</p>

      <!-- 人格主卡 -->
      <section class="hero-card rise d1">
        <div class="hc-glow" aria-hidden="true"></div>
        <div class="hc-emblem"><div class="hc-ring"></div><PersonaEmblem :emblem="persona.emblem" :color="persona.color" :size="118" /></div>
        <div class="hc-body">
          <h1 class="hc-name">{{ persona.name_cn }}</h1>
          <p class="hc-en">{{ persona.name_en }}</p>
          <p class="hc-tag">{{ persona.tagline }}</p>
          <div class="hc-axes">
            <span class="chip">素养 · {{ r.lit.label }}</span>
            <span class="chip">风险 · {{ r.risk.label }}</span>
            <span class="chip">韧性 · {{ r.resilienceScore }}/100</span>
          </div>
        </div>
      </section>

      <p class="long rise d2">{{ persona.long }}</p>

      <div class="divider">◆</div>

      <div class="grid rise d3">
        <section class="frame panel">
          <h3>金融素养 <span class="faint">Literacy</span></h3>
          <div v-for="b in litRows" :key="b.name" class="bar">
            <div class="bar-top"><span :class="{strong:b.top}">{{ b.name }}</span><span class="faint">{{ b.pct }}%</span></div>
            <div class="bar-track"><div class="bar-fill" :class="{strong:b.top}" :style="{ width:b.pct+'%' }"></div></div>
          </div>
          <p class="note faint">最可能落入「{{ r.lit.label }}」档,上为各档置信度。</p>
        </section>

        <section class="frame panel">
          <h3>风险偏好 <span class="faint">Risk</span></h3>
          <div v-for="b in riskRows" :key="b.name" class="bar">
            <div class="bar-top"><span :class="{strong:b.top}">{{ b.name }}</span><span class="faint">{{ b.pct }}%</span></div>
            <div class="bar-track"><div class="bar-fill" :class="{strong:b.top}" :style="{ width:b.pct+'%' }"></div></div>
          </div>
          <p class="note faint">风险承受倾向更接近「{{ r.risk.label }}」。</p>
        </section>

        <section class="frame panel meter-panel">
          <h3>财务韧性 <span class="faint">Resilience</span></h3>
          <ScoreMeter :score="r.resilienceScore" :label="resLevel.label" />
          <p class="note faint">{{ resLevel.desc }}</p>
        </section>
      </div>

      <div class="actions rise d4">
        <button class="btn btn-primary" @click="retake">重新测试</button>
        <button class="btn btn-ghost" @click="router.push('/gallery')">看看其他人格</button>
        <button class="btn btn-ghost" @click="copyResult">复制结果</button>
      </div>

      <button class="whatif-cta rise d4" @click="router.push({ path: '/method', query: { lab: 'whatif' } })">
        改变什么最能提升你的韧性?去 What-if 实验台,让模型当场回答 →
      </button>

      <p class="disc faint rise d5">{{ disclaimer }}
        <RouterLink to="/method" class="ulink">模型是怎么算的？</RouterLink>
      </p>
    </div>
  </main>
</template>

<style scoped>
.result{padding:48px 0 20px}
.center{display:flex;justify-content:center}

.hero-card{position:relative;display:flex;align-items:center;gap:34px;padding:44px 46px;border-radius:var(--r-2xl);overflow:hidden;
  background:
    radial-gradient(120% 140% at 12% 0%, color-mix(in srgb,var(--accent) 20%,#fff) 0%, transparent 55%),
    linear-gradient(150deg, color-mix(in srgb,var(--accent) 8%,var(--card)), var(--card));
  box-shadow:0 30px 80px color-mix(in srgb,var(--accent) 22%, rgba(19,32,46,.18));
  border:1px solid color-mix(in srgb,var(--accent) 28%,var(--line))}
.hero-card::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1.5px;
  background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 60%,#e9d089),rgba(220,210,191,.2) 50%,color-mix(in srgb,var(--accent) 40%,#c79a3a));
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;pointer-events:none}
.hc-glow{position:absolute;width:300px;height:300px;border-radius:50%;filter:blur(80px);opacity:.35;
  background:var(--accent);right:-60px;top:-120px}
.hc-emblem{position:relative;width:160px;height:160px;flex:none;display:grid;place-items:center;border-radius:50%;
  background:radial-gradient(circle at 36% 30%,#fff,color-mix(in srgb,var(--accent) 10%,#fff));box-shadow:var(--shadow)}
.hc-ring{position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 0deg,#e9d089,var(--accent),#9a6c22,var(--accent),#e9d089);
  -webkit-mask:radial-gradient(farthest-side,transparent calc(100% - 3px),#000 calc(100% - 2px));mask:radial-gradient(farthest-side,transparent calc(100% - 3px),#000 calc(100% - 2px));opacity:.7;animation:spin 22s linear infinite}
.hc-name{font-size:clamp(2.1rem,5vw,3rem);color:var(--accent);line-height:1.05}
.hc-en{font-family:var(--display);font-style:italic;color:var(--ink-soft);font-size:1.12rem;margin-top:2px}
.hc-tag{font-size:1.14rem;margin-top:14px;max-width:48ch}
.hc-axes{display:flex;gap:10px;margin-top:18px;flex-wrap:wrap}
.chip{padding:.4em 1.05em;border-radius:999px;font-size:.9rem;font-weight:600;
  background:color-mix(in srgb,var(--accent) 14%,#fff);color:var(--accent);border:1px solid color-mix(in srgb,var(--accent) 22%,transparent)}

.long{max-width:70ch;margin:32px auto 0;font-size:1.12rem;line-height:1.9;text-align:center;color:var(--ink-soft)}
.divider{margin:40px auto 0;color:var(--gold);font-size:.7rem;letter-spacing:.4em}

.grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:18px;margin-top:32px}
.panel{padding:28px 26px;transition:transform .3s var(--ease),box-shadow .3s var(--ease)}
.panel:hover{transform:translateY(-4px);box-shadow:var(--shadow-lg)}
.panel h3{font-size:1.24rem;margin-bottom:18px;display:flex;align-items:baseline;gap:.5em}
.panel h3 .faint{font-family:var(--display);font-style:italic;font-size:.62em;font-weight:500}
.bar{margin-bottom:15px}
.bar-top{display:flex;justify-content:space-between;font-size:.95rem;margin-bottom:6px}
.bar-top .strong{font-weight:700;color:var(--accent)}
.bar-track{height:9px;background:var(--paper-2);border-radius:999px;overflow:hidden}
.bar-fill{height:100%;border-radius:999px;background:var(--ink-faint);transition:width .9s var(--ease)}
.bar-fill.strong{background:linear-gradient(90deg,var(--accent),color-mix(in srgb,var(--accent) 45%,var(--gold-2)))}
.note{font-size:.86rem;margin-top:8px;line-height:1.6}
.meter-panel{display:flex;flex-direction:column;align-items:center;text-align:center}
.meter-panel h3{align-self:flex-start}

.actions{display:flex;gap:12px;justify-content:center;margin-top:42px;flex-wrap:wrap}
.whatif-cta{display:block;margin:18px auto 0;padding:.85em 1.6em;border-radius:14px;font-weight:600;font-size:.95rem;
  color:var(--gold-3);background:linear-gradient(160deg,var(--gold-soft),#fffdf8);border:1px solid var(--gold-2);
  transition:all .25s var(--ease)}
.whatif-cta:hover{transform:translateY(-2px);box-shadow:var(--shadow-gold)}
.disc{max-width:64ch;margin:28px auto 0;text-align:center;font-size:.86rem;line-height:1.7}
.ulink{text-decoration:underline;text-underline-offset:3px;color:var(--gold)}

@media (max-width:880px){
  .hero-card{flex-direction:column;text-align:center;gap:22px;padding:34px 24px}
  .hc-tag{margin-inline:auto}.hc-axes{justify-content:center}
  .grid{grid-template-columns:1fr}
}
</style>
