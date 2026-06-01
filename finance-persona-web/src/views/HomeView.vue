<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import PersonaEmblem from '../components/PersonaEmblem.vue'
import Counter from '../components/Counter.vue'
import { dimensions, facts } from '../data/content.js'
import { loadMeta, preloadModel } from '../store.js'
const router = useRouter()
const emblems = ['rocket','scale','shield','uparrow','yinyang','piggy','dice','book','seedling']
const fig = (name) => import.meta.env.BASE_URL + 'figures/' + name
function warmQuiz() {
  loadMeta().then(() => preloadModel()).catch(() => {})
}
onMounted(() => {
  const warm = () => loadMeta().catch(() => {})
  if ('requestIdleCallback' in window) window.requestIdleCallback(warm, { timeout: 1500 })
  else window.setTimeout(warm, 600)
})
</script>

<template>
  <main>
    <!-- ===== HERO(深色戏剧化)===== -->
    <section class="hero">
      <div class="hero-bg" aria-hidden="true">
        <span class="blob b1"></span><span class="blob b2"></span><span class="blob b3"></span>
        <svg class="spark" viewBox="0 0 600 120" preserveAspectRatio="none">
          <polyline points="0,90 60,70 120,82 180,48 240,60 300,30 360,44 420,18 480,32 540,8 600,20"
            fill="none" stroke="url(#sg)" stroke-width="2.5" stroke-linejoin="round"/>
          <defs><linearGradient id="sg" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stop-color="#c79a3a" stop-opacity="0"/><stop offset="1" stop-color="#e9d089"/>
          </linearGradient></defs>
        </svg>
      </div>

      <div class="container hero-in">
        <div class="hero-copy">
          <p class="eyebrow on rise">Financial Personality · NFCS 2009–2024</p>
          <h1 class="rise d1">读懂你的<br><span class="gold-text">理财与投资人格</span></h1>
          <p class="lead rise d2">
            回答 28 个轻松的问题,由在 <strong>16 万真实金融行为样本</strong>上训练的 LightGBM 模型,
            推断你的金融素养与风险偏好,落入九种人格之一,并附一份财务韧性分。
          </p>
          <div class="hero-cta rise d3">
            <button class="btn btn-primary" @pointerenter="warmQuiz" @focus="warmQuiz" @touchstart.passive="warmQuiz" @click="router.push('/quiz')">开始测试 →</button>
            <button class="btn btn-ghost-light" @click="router.push('/data')">查看数据分析</button>
          </div>
          <p class="trust rise d4">约 2 分钟 · 无需注册 · 全程在你的浏览器中完成推理</p>
        </div>

        <div class="hero-art rise d3" aria-hidden="true">
          <div class="medallion">
            <div class="ring"></div>
            <div class="grid9">
              <div class="cell" v-for="(e,i) in emblems" :key="e" :style="{ animationDelay:(i*0.18)+'s' }">
                <PersonaEmblem :emblem="e" :size="40" :color="i%3===0 ? '#e9d089' : i%3===1 ? '#9fb4c6' : '#cfa23c'" />
              </div>
            </div>
          </div>
        </div>
      </div>
      <div class="hero-fade"></div>
    </section>

    <!-- ===== 统计(叠在英雄区下沿)===== -->
    <section class="container stats-wrap">
      <div class="stats glass rise">
        <div class="stat" v-for="(f,i) in facts" :key="f.l">
          <div class="stat-n gold-text"><Counter :value="f.n" /></div>
          <div class="stat-l">{{ f.l }}</div>
        </div>
      </div>
    </section>

    <!-- ===== 三维度 ===== -->
    <section class="container sec">
      <div class="sec-head">
        <p class="eyebrow">三个维度,一个画像</p>
        <h2>测试在测什么</h2>
      </div>
      <div class="dim-grid">
        <article class="dim frame" v-for="(d,i) in dimensions" :key="d.key" :style="{ animationDelay:(i*0.08)+'s' }">
          <span class="dim-bar"></span>
          <div class="dim-badge">{{ d.emoji }}</div>
          <h3>{{ d.title }}<span class="dim-en">{{ d.en }}</span></h3>
          <p class="muted">{{ d.desc }}</p>
        </article>
      </div>
    </section>

    <div class="divider">◆</div>

    <!-- ===== 数据洞察 teaser(深色)===== -->
    <section class="container">
      <div class="insight">
        <div class="insight-bg" aria-hidden="true"><span class="blob b1"></span></div>
        <figure class="insight-fig">
          <img :src="fig('F14_persona_grid.png')" alt="九宫格金融人格真实分布图" loading="lazy" />
        </figure>
        <div class="insight-side">
          <div class="insight-text">
            <p class="eyebrow on">来自真实数据</p>
            <h3>这套画像背后,<br>是十余年的金融行为追踪</h3>
            <p>“中间档”最难判定、财务满意度与资产参与度最能解释画像、近年家庭财务重新承压——这些洞察都在数据分析页。</p>
            <button class="btn btn-ghost-light" @click="router.push('/data')">进入数据分析 →</button>
          </div>
          <div class="insight-stat">
            <div class="big gold-text">21.12%</div>
            <p>最常见人格「稳健配置师」<br>(高素养 × 平衡)的占比</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ===== 九型 teaser ===== -->
    <section class="container sec">
      <div class="sec-head row">
        <div><p class="eyebrow">素养 × 风险 · 3 × 3</p><h2>九种金融人格</h2></div>
        <button class="btn btn-ghost" @click="router.push('/gallery')">查看图鉴 →</button>
      </div>
      <div class="nine-row">
        <button class="chip" v-for="e in emblems" :key="e" @click="router.push('/gallery')">
          <PersonaEmblem :emblem="e" :size="40" color="#16263a" />
        </button>
      </div>
    </section>

    <!-- ===== 结尾 CTA(深色 + 流光)===== -->
    <section class="container">
      <div class="cta">
        <div class="cta-bg" aria-hidden="true"><span class="blob b2"></span><span class="blob b3"></span></div>
        <h2>准备好认识你的<span class="gold-text">金融人格</span>了吗?</h2>
        <p>两分钟,一份由真实数据训练的模型为你写就的画像。</p>
        <button class="btn btn-primary big-cta" @pointerenter="warmQuiz" @focus="warmQuiz" @touchstart.passive="warmQuiz" @click="router.push('/quiz')">立即开始测试 →</button>
      </div>
    </section>
  </main>
</template>

<style scoped>
/* HERO */
.hero{position:relative;padding:96px 0 130px;background:var(--grad-navy);overflow:hidden;isolation:isolate}
.hero-bg{position:absolute;inset:0;z-index:-1;overflow:hidden}
.hero-bg .blob{position:absolute;border-radius:50%;filter:blur(70px);opacity:.5;animation:auroraShift 16s ease-in-out infinite}
.hero-bg .b1{width:520px;height:520px;background:#1f6f5c55;top:-160px;left:-120px}
.hero-bg .b2{width:480px;height:480px;background:#a9762a4d;bottom:-180px;right:-80px;animation-delay:-5s}
.hero-bg .b3{width:360px;height:360px;background:#26405a99;top:30%;left:55%;animation-delay:-9s}
.hero-bg::before{content:"";position:absolute;inset:0;opacity:.5;
  background-image:linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);
  background-size:42px 42px;-webkit-mask-image:radial-gradient(circle at 30% 40%,#000,transparent 75%);mask-image:radial-gradient(circle at 30% 40%,#000,transparent 75%)}
.spark{position:absolute;left:0;right:0;bottom:8%;width:100%;height:120px;opacity:.5}
.hero-fade{position:absolute;left:0;right:0;bottom:0;height:120px;background:linear-gradient(180deg,transparent,var(--paper))}

.hero-in{position:relative;display:grid;grid-template-columns:1.18fr .82fr;gap:46px;align-items:center}
.hero-copy{color:var(--on-dark)}
.eyebrow.on{color:var(--gold-1)}
.eyebrow.on::before{background:var(--grad-gold)}
.hero h1{font-size:clamp(2.8rem,6.2vw,4.7rem);letter-spacing:-.015em;color:#fff;line-height:1.08}
.lead{font-size:1.18rem;max-width:38ch;margin:24px 0 30px;color:var(--on-dark-soft)}
.lead strong{color:#fff}
.hero-cta{display:flex;gap:14px;flex-wrap:wrap}
.trust{margin-top:20px;font-size:.9rem;color:var(--on-dark-faint)}

.hero-art{display:flex;justify-content:center}
.medallion{position:relative;width:330px;height:330px;display:grid;place-items:center}
.medallion .ring{position:absolute;inset:0;border-radius:50%;
  background:conic-gradient(from 0deg,#e9d089,#9a6c22,#e9d089,#9a6c22,#e9d089);
  -webkit-mask:radial-gradient(farthest-side,transparent calc(100% - 3px),#000 calc(100% - 2px));
          mask:radial-gradient(farthest-side,transparent calc(100% - 3px),#000 calc(100% - 2px));
  opacity:.85;animation:spin 26s linear infinite}
.medallion::before{content:"";position:absolute;width:78%;height:78%;border-radius:50%;
  background:radial-gradient(circle at 38% 32%,rgba(255,255,255,.06),rgba(20,32,46,.6));border:1px solid rgba(233,208,137,.25);
  box-shadow:inset 0 0 60px rgba(0,0,0,.4),0 30px 70px rgba(0,0,0,.45)}
.grid9{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding:18px}
.cell{width:60px;height:60px;display:grid;place-items:center;border-radius:16px;
  background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.12);backdrop-filter:blur(4px);
  animation:float 5.5s ease-in-out infinite}

/* STATS */
.stats-wrap{margin-top:-66px;position:relative;z-index:3}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:26px 20px;border-radius:var(--r-lg)}
.stat{text-align:center;position:relative}
.stat+.stat::before{content:"";position:absolute;left:0;top:18%;height:64%;width:1px;background:var(--line)}
.stat-n{font-family:var(--serif);font-weight:700;font-size:2rem;line-height:1}
.stat-l{color:var(--ink-soft);font-size:.9rem;margin-top:6px}

/* SECTIONS */
.sec{margin-top:74px}
.sec-head{margin-bottom:26px}
.sec-head h2{font-size:2.1rem;margin-top:8px}
.sec-head.row{display:flex;justify-content:space-between;align-items:flex-end}

.dim-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.dim{position:relative;padding:30px 26px 28px;overflow:hidden;animation:rise .7s var(--ease) both;
  transition:transform .32s var(--ease),box-shadow .32s var(--ease)}
.dim:hover{transform:translateY(-6px);box-shadow:var(--shadow-lg)}
.dim-bar{position:absolute;top:0;left:0;right:0;height:3px;background:var(--grad-gold)}
.dim-badge{width:54px;height:54px;border-radius:50%;display:grid;place-items:center;font-size:1.5rem;margin-bottom:14px;
  background:radial-gradient(circle at 35% 30%,var(--gold-soft),#fff);border:1px solid var(--line)}
.dim h3{font-size:1.32rem;display:flex;align-items:baseline;gap:.6em;flex-wrap:wrap}
.dim-en{font-family:var(--display);font-style:italic;font-weight:500;color:var(--gold);font-size:.66em}
.dim p{margin-top:10px;font-size:.98rem;line-height:1.78}

.divider{margin:64px auto 0;font-size:.7rem;letter-spacing:.4em}

/* INSIGHT(深色) */
.insight{position:relative;margin-top:40px;border-radius:var(--r-xl);overflow:hidden;background:var(--grad-navy);
  display:grid;grid-template-columns:minmax(320px,.86fr) minmax(360px,1fr);grid-template-areas:"copy figure";
  gap:46px;align-items:center;padding:42px 46px;color:var(--on-dark);box-shadow:var(--shadow-lg)}
.insight-bg{position:absolute;inset:0;z-index:0;overflow:hidden}
.insight-bg .blob{position:absolute;width:380px;height:380px;border-radius:50%;filter:blur(70px);opacity:.4;background:#a9762a;top:-120px;right:-60px}
.insight>*{position:relative;z-index:1}
.insight-fig{grid-area:figure;justify-self:center;align-self:center;width:min(100%,460px);margin:0;background:#fffdf8;border:1px solid rgba(255,255,255,.18);border-radius:18px;padding:10px;box-shadow:0 18px 44px rgba(0,0,0,.22)}
.insight-fig img{width:100%;height:auto;border-radius:10px}
.insight-side{grid-area:copy;display:grid;gap:24px;align-content:center;justify-self:start;align-self:center;max-width:440px}
.insight h3{font-size:1.7rem;color:#fff;margin:8px 0 12px}
.insight p{color:var(--on-dark-soft);margin-bottom:18px}
.insight-stat{display:flex;align-items:center;gap:20px;border-top:1px solid rgba(255,255,255,.14);padding-top:22px}
.insight-stat .big{font-family:var(--serif);font-weight:700;font-size:3.6rem;line-height:1}
.insight-stat p{color:var(--on-dark-soft);font-size:.92rem;margin:0}

/* NINE */
.nine-row{display:grid;grid-template-columns:repeat(9,1fr);gap:12px}
.chip{aspect-ratio:1;display:grid;place-items:center;border-radius:18px;cursor:pointer;
  background:var(--card);border:1px solid var(--line);transition:all .28s var(--ease)}
.chip:hover{transform:translateY(-6px);border-color:var(--gold);box-shadow:var(--shadow-gold)}

/* CTA */
.cta{position:relative;margin-top:66px;border-radius:var(--r-2xl);overflow:hidden;text-align:center;padding:58px 30px 62px;
  background:var(--grad-navy);color:var(--on-dark);box-shadow:var(--shadow-lg)}
.cta-bg{position:absolute;inset:0;z-index:0;overflow:hidden}
.cta-bg .blob{position:absolute;border-radius:50%;filter:blur(80px);opacity:.4}
.cta-bg .b2{width:420px;height:420px;background:#1f6f5c;left:-80px;bottom:-160px}
.cta-bg .b3{width:380px;height:380px;background:#a9762a;right:-60px;top:-140px}
.cta>*{position:relative;z-index:1}
.cta h2{font-size:clamp(1.7rem,4vw,2.4rem);color:#fff;margin-bottom:12px}
.cta p{color:var(--on-dark-soft);margin-bottom:26px}
.big-cta{padding:1.05em 2.2em;font-size:1.08rem}

@media (max-width:880px){
  .hero{padding:72px 0 110px}
  .hero-in{grid-template-columns:1fr;gap:34px}.hero-art{order:-1}
  .medallion{width:270px;height:270px}.cell{width:52px;height:52px}
  .stats{grid-template-columns:repeat(2,1fr);gap:14px}
  .stat:nth-child(3)::before,.stat:nth-child(2)::before,.stat:nth-child(4)::before{display:none}
  .dim-grid{grid-template-columns:1fr}
  .insight{grid-template-columns:1fr;grid-template-areas:"figure" "copy";padding:28px 22px;gap:24px}
  .insight-side{max-width:none;justify-self:stretch}
  .insight-stat{padding-top:20px}
  .nine-row{grid-template-columns:repeat(5,1fr)}
  .sec-head.row{flex-direction:column;align-items:flex-start;gap:14px}
}
@media (max-width:560px){
  .insight-stat{display:block;text-align:center}
  .insight-stat p{margin-top:8px}
}
</style>
