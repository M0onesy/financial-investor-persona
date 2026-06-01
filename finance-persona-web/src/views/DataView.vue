<script setup>
import { useRouter } from 'vue-router'
import { dataInsights, facts, dataSource } from '../data/content.js'
const router = useRouter()
const fig = (name) => import.meta.env.BASE_URL + 'figures/' + name
</script>

<template>
  <main class="data">
    <div class="container">
      <header class="d-head rise">
        <p class="eyebrow">Data · 数据分析</p>
        <h1>画像背后的真实数据</h1>
        <p class="muted">下列图表均由建模管线在真实 NFCS 2009–2024 样本上自动生成。读懂它们,也就读懂了这套金融人格是怎样从数据中浮现的。</p>
      </header>

      <div class="facts rise d1">
        <div class="fact" v-for="f in facts" :key="f.l">
          <div class="fact-n">{{ f.n }}</div><div class="fact-l faint">{{ f.l }}</div>
        </div>
      </div>

      <section class="insights">
        <article v-for="(it,i) in dataInsights" :key="it.img" class="ins card rise" :class="{ flip: i%2===1 }">
          <figure class="ins-fig"><img :src="fig(it.img)" :alt="it.title" loading="lazy" /></figure>
          <div class="ins-body">
            <span class="ins-no">{{ String(i+1).padStart(2,'0') }}</span>
            <h3>{{ it.title }}</h3>
            <p class="muted">{{ it.text }}</p>
          </div>
        </article>
      </section>

      <div class="d-foot card rise">
        <p class="muted">想知道这些图是用什么模型、怎样训练出来的?</p>
        <div class="d-foot-cta">
          <button class="btn btn-ghost" @click="router.push('/method')">方法与模型 →</button>
          <button class="btn btn-primary" @click="router.push('/quiz')">开始测试 →</button>
        </div>
        <p class="faint src">数据来源:<a :href="dataSource.url" target="_blank" rel="noopener" class="ulink">{{ dataSource.name }}</a></p>
      </div>
    </div>
  </main>
</template>

<style scoped>
.data{padding:50px 0 20px}
.d-head{max-width:64ch;margin-bottom:28px}
.d-head h1{font-size:clamp(1.9rem,4.5vw,2.7rem);margin:6px 0 12px}

.facts{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:40px;
  padding:24px 22px;background:var(--grad-navy);border-radius:var(--r-lg);box-shadow:var(--shadow-lg)}
.fact{text-align:center}
.fact-n{font-family:var(--serif);font-weight:700;font-size:1.8rem;background:var(--grad-gold);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.fact-l{color:#b9c2cf!important;font-size:.86rem;margin-top:2px}

.insights{display:flex;flex-direction:column;gap:22px}
.ins{display:grid;grid-template-columns:1.15fr .85fr;gap:28px;align-items:center;padding:24px 26px;
  transition:transform .3s var(--ease),box-shadow .3s var(--ease)}
.ins:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.ins.flip .ins-fig{order:2}
.ins-fig{margin:0;background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:12px;overflow:hidden}
.ins-fig img{width:100%;height:auto;border-radius:8px}
.ins-no{font-family:var(--display);font-style:italic;font-size:1.5rem;color:var(--gold)}
.ins-body h3{font-size:1.4rem;margin:4px 0 10px}
.ins-body p{font-size:1rem;line-height:1.8}

.d-foot{margin-top:34px;padding:30px 32px;text-align:center}
.d-foot-cta{display:flex;gap:12px;justify-content:center;margin:16px 0 14px;flex-wrap:wrap}
.src{font-size:.86rem}
.ulink{text-decoration:underline;text-underline-offset:3px;color:var(--gold)}

@media (max-width:820px){
  .facts{grid-template-columns:repeat(2,1fr)}
  .ins{grid-template-columns:1fr;gap:16px}
  .ins.flip .ins-fig{order:0}
}
</style>
