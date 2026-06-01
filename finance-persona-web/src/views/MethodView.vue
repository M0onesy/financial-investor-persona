<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { store, loadModel } from '../store.js'
import { methodIntro, dimensions, disclaimer, dataSource } from '../data/content.js'

const router = useRouter()
const ready = ref(false)
const taskMeta = [
  { key: 'literacy', name: '金融素养', note: '低 / 中 / 高', src: 'Big-5 客观知识题答对数' },
  { key: 'risk', name: '风险偏好', note: '保守 / 平衡 / 进取', src: '自报投资风险承受意愿' },
  { key: 'resilience', name: '财务韧性', note: '脆弱 / 韧性充足', src: '应急筹资·储蓄·账单·债务合成' },
]
const stats = computed(() => {
  if (!store.model) return []
  return taskMeta.map(t => {
    const m = store.model.tasks[t.key]
    return { ...t, f1: m.cv_macro_f1, acc: m.cv_bal_acc, n: m.n_train, trees: m.trees.length }
  })
})
const featCount = computed(() => store.model ? store.model.features.length : 0)
onMounted(async () => { await loadModel(); ready.value = true })
</script>

<template>
  <main class="method">
    <div class="container">
      <header class="m-head rise">
        <p class="eyebrow">Method · 方法与模型</p>
        <h1>方法与模型</h1>
      </header>

      <section class="prose rise d1">
        <p v-for="(p,i) in methodIntro" :key="i" v-html="p"></p>
      </section>

      <!-- 三个任务与标签 -->
      <section class="rise d2">
        <h2 class="m-h2">三个任务,各有真实标签</h2>
        <div class="task-grid">
          <div class="task card" v-for="d in dimensions" :key="d.key">
            <div class="task-emoji">{{ d.emoji }}</div>
            <h3>{{ d.title }}</h3>
            <p class="muted">{{ d.desc }}</p>
          </div>
        </div>
      </section>

      <!-- 模型与表现 -->
      <section class="rise d3">
        <h2 class="m-h2">随机森林与交叉验证表现</h2>
        <p class="muted m-sub">每个维度训练一片随机森林。下列为其在真实数据上的 <strong>5 折交叉验证</strong>成绩(非训练集自评),数据直接读自随附的 <code>model.json</code>。</p>
        <div v-if="ready" class="stat-grid">
          <div class="stat card" v-for="s in stats" :key="s.key">
            <h3>{{ s.name }}</h3>
            <p class="stat-note faint">{{ s.note }} · 标签来自{{ s.src }}</p>
            <div class="stat-nums">
              <div><b>{{ s.f1.toFixed(3) }}</b><span class="faint">宏 F1</span></div>
              <div><b>{{ s.acc.toFixed(3) }}</b><span class="faint">平衡准确率</span></div>
            </div>
            <p class="stat-foot faint">{{ s.trees }} 棵树 · 训练样本 {{ s.n.toLocaleString() }}</p>
          </div>
        </div>
        <p class="muted small">共使用 {{ featCount }} 道可作答的人口学与行为特征作为输入;每个任务都已剔除其标签来源题以避免信息泄漏。财务韧性最易预测,金融素养与风险偏好为中等可预测——客观资源约束往往比主观知识 / 态度更易被特征解释。</p>
      </section>

      <!-- 端到端流程 -->
      <section class="rise d4">
        <h2 class="m-h2">端到端流程</h2>
        <ol class="flow">
          <li><b>真实标签</b><span class="muted">由 NFCS 客观题与自报构造素养 / 风险 / 韧性标签</span></li>
          <li><b>训练随机森林</b><span class="muted">在约 16 万样本上拟合,交叉验证选参</span></li>
          <li><b>导出为 JSON</b><span class="muted">把每棵树的结构导出成浏览器可运行的 model.json</span></li>
          <li><b>端侧推理</b><span class="muted">你的回答在本机完成预测,不上传任何数据</span></li>
        </ol>
      </section>

      <section class="src-box rise d5">
        <p><strong>数据来源:</strong><a :href="dataSource.url" target="_blank" rel="noopener" class="ulink">{{ dataSource.name }}</a></p>
        <p class="faint disc">{{ disclaimer }}</p>
        <RouterLink to="/quiz" class="btn btn-primary" style="margin-top:18px">开始测试 →</RouterLink>
      </section>
    </div>
  </main>
</template>

<style scoped>
.method{padding:50px 0 20px}
.m-head{margin-bottom:26px}
.m-head h1{font-size:clamp(1.9rem,4.5vw,2.7rem);margin-top:6px}
.prose{max-width:68ch;font-size:1.12rem;line-height:1.9}
.prose p{margin-bottom:14px;color:var(--ink-soft)}
.prose :deep(strong){color:var(--ink)}

.m-h2{font-size:1.6rem;margin:48px 0 8px}
.m-sub{max-width:66ch;margin-bottom:20px}
.m-sub code,.small code{background:var(--paper-2);padding:.1em .4em;border-radius:6px;font-size:.9em}

.task-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.task{padding:24px 22px}
.task-emoji{font-size:1.6rem;margin-bottom:8px}
.task h3{font-size:1.2rem;margin-bottom:8px}
.task p{font-size:.95rem;line-height:1.7}

.stat-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.stat{padding:24px 22px}
.stat h3{font-size:1.25rem}
.stat-note{font-size:.84rem;margin-top:2px}
.stat-nums{display:flex;gap:24px;margin:16px 0 10px}
.stat-nums b{font-family:var(--serif);font-size:1.9rem;color:var(--jade-deep);display:block;line-height:1}
.stat-nums span{font-size:.8rem}
.stat-foot{font-size:.82rem;border-top:1px solid var(--line);padding-top:10px}
.small{max-width:72ch;margin-top:18px;font-size:.95rem;line-height:1.75}

.flow{list-style:none;counter-reset:s;display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.flow li{counter-increment:s;padding:22px 20px 20px;background:var(--card);border:1px solid var(--line);
  border-radius:var(--r);display:flex;flex-direction:column;gap:6px}
.flow li::before{content:counter(s);font-family:var(--serif);font-weight:900;color:var(--gold);font-size:1.4rem}
.flow b{font-size:1.05rem}.flow span{font-size:.9rem;line-height:1.6}

.src-box{margin-top:44px;padding:28px 30px;background:var(--card);border:1px solid var(--line);border-radius:var(--r-lg)}
.ulink{text-decoration:underline;text-underline-offset:3px;color:var(--gold)}
.disc{margin-top:10px;font-size:.88rem;line-height:1.7}

@media (max-width:820px){.task-grid,.stat-grid,.flow{grid-template-columns:1fr}}
</style>
