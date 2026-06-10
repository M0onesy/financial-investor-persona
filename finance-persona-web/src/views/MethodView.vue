<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { store, loadMeta } from '../store.js'
import { methodIntro, dimensions, disclaimer, dataSource } from '../data/content.js'
import {
  treeRules, pipelineSteps, modelComparison, depthScan, overfit, learning,
  importanceTop, confusion, perClass,
} from '../data/research.js'
import LabPanel from '../components/labs/LabPanel.vue'
import SegTabs from '../components/labs/SegTabs.vue'
import Lightbox from '../components/labs/Lightbox.vue'
import RuleTree from '../components/labs/RuleTree.vue'
import WhatIfLab from '../components/labs/WhatIfLab.vue'

const router = useRouter()
const route = useRoute()
const ready = ref(false)
const fig = (name) => import.meta.env.BASE_URL + 'figures/' + name

/* 灯箱 */
const lbSrc = ref(''); const lbCap = ref('')
function openFig(name, cap) { lbSrc.value = fig(name); lbCap.value = cap || '' }

/* What-if 锚点 */
const whatifEl = ref(null)
onMounted(async () => {
  try { await loadMeta() } catch {}
  ready.value = true
  if (route.query.lab === 'whatif') {
    await nextTick()
    setTimeout(() => whatifEl.value?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 120)
  }
})

const taskTabs = [
  { key: 'literacy', label: '金融素养' },
  { key: 'risk', label: '风险偏好' },
  { key: 'resilience', label: '财务韧性' },
]
const taskName = (k) => taskTabs.find(t => t.key === k)?.label || k

/* ── 任务卡 + 类别先验 ── */
const priorSegs = (key) => {
  const t = store.meta?.tasks?.[key]; if (!t) return []
  const order = { literacy: ['低', '中', '高'], risk: ['保守', '平衡', '进取'], resilience: ['脆弱', '韧性充足'] }
  return order[key].map(c => ({ cls: c, pct: (t.class_prior[c] || 0) * 100 }))
}

/* ── LAB 01 学出来的树 ── */
const treeTab = ref('literacy')

/* ── 六步流程 ── */
const stepIdx = ref(0)

/* ── LAB 02 模型对比 ── */
const cmpTask = ref('literacy')
const cmpMetric = ref('f1')
const cmpAll = ref(false)
const cmpModels = computed(() => cmpAll.value ? [...modelComparison.core, ...modelComparison.extra] : modelComparison.core)
const cmpVals = computed(() => cmpModels.value.map(m => modelComparison.rows[cmpTask.value][m][cmpMetric.value]))
const cmpDomain = computed(() => {
  const lo = Math.min(...cmpVals.value); const hi = Math.max(...cmpVals.value)
  const pad = Math.max(0.01, (hi - lo) * 0.3)
  return [Math.max(0, lo - pad), Math.min(1, hi + pad)]
})
const CW = 660; const CH = 264; const CP = { l: 52, r: 14, t: 18, b: 44 }
const cy = (v) => CP.t + (1 - (v - cmpDomain.value[0]) / (cmpDomain.value[1] - cmpDomain.value[0])) * (CH - CP.t - CP.b)
const cSlot = computed(() => (CW - CP.l - CP.r) / cmpModels.value.length)
const metricName = computed(() => modelComparison.metrics.find(m => m.key === cmpMetric.value)?.name || '')

/* ── LAB 03 深度扫描 ── */
const dpTask = ref('literacy')
const dp = computed(() => depthScan[dpTask.value])
const DW = 660; const DH = 280; const DP = { l: 54, r: 18, t: 16, b: 38 }
const dx = (i) => DP.l + (i * (DW - DP.l - DP.r)) / (depthScan.axis.length - 1)
const dpDomain = computed(() => {
  const lows = dp.value.f1.map((v, i) => v - dp.value.std[i])
  const his = dp.value.f1.map((v, i) => v + dp.value.std[i])
  const lo = Math.min(...lows); const hi = Math.max(...his)
  const pad = Math.max(0.004, (hi - lo) * 0.18)
  return [lo - pad, hi + pad]
})
const dy = (v) => DP.t + (1 - (v - dpDomain.value[0]) / (dpDomain.value[1] - dpDomain.value[0])) * (DH - DP.t - DP.b)
const dpLine = computed(() => dp.value.f1.map((v, i) => `${dx(i)},${dy(v)}`).join(' '))
const dpBand = computed(() => {
  const up = dp.value.f1.map((v, i) => `${dx(i)},${dy(v + dp.value.std[i])}`)
  const dn = dp.value.f1.map((v, i) => `${dx(i)},${dy(v - dp.value.std[i])}`).reverse()
  return [...up, ...dn].join(' ')
})
const dpBestIdx = computed(() => depthScan.axis.indexOf(dp.value.best))
const dpHover = ref(-1)
const dpNote = {
  literacy: '宏 F1 在深度 6 处见顶,继续加深反而一路走低,“不限制”时最差——典型的过拟合信号。',
  risk: '深度 4 即达峰值;风险标签的有效结构很浅,树一深就开始记噪声。',
  resilience: '深度 8 附近见顶,其后进入平台——韧性信号强而稳,对深度不敏感。',
}

/* ── LAB 04 过拟合 ── */
const ofTask = ref('literacy')
const ofRows = computed(() => overfit.filter(r => r.task === ofTask.value))
const ofDomain = computed(() => {
  const vs = ofRows.value.flatMap(r => [r.train, r.test])
  const lo = Math.min(...vs); const hi = Math.max(...vs)
  const pad = Math.max(0.008, (hi - lo) * 0.18)
  return [lo - pad, hi + pad]
})
const ofX = (v) => 170 + ((v - ofDomain.value[0]) / (ofDomain.value[1] - ofDomain.value[0])) * 380

/* ── LAB 05 学习曲线 ── */
const lcTask = ref('risk')

/* ── LAB 06 置换重要性 ── */
const impTask = ref('resilience')
const impRows = computed(() => importanceTop[impTask.value])
const impMax = computed(() => Math.max(...impRows.value.map(r => r.imp + r.std)))
const impSel = ref(0)
const fieldQ = (f) => store.meta?.features?.find(x => x.field === f)?.q || f
const fieldName = (f) => {
  const q = fieldQ(f)
  return q.length > 14 ? q.slice(0, 13) + '…' : q
}

/* ── LAB 07 混淆矩阵 ── */
const cmTask = ref('literacy')
const cm = computed(() => confusion[cmTask.value])
const cmRowSum = computed(() => cm.value.m.map(r => r.reduce((a, b) => a + b, 0)))
const cmSel = ref({ i: 0, j: 0 })
const cmCell = computed(() => {
  const { i, j } = cmSel.value
  const v = cm.value.m[i]?.[j] ?? 0
  return { i, j, v, pct: cmRowSum.value[i] ? (v / cmRowSum.value[i]) * 100 : 0 }
})

/* ── 成绩单 ── */
const stats = computed(() => {
  if (!store.meta) return []
  return taskTabs.map(t => {
    const m = store.meta.tasks[t.key]
    const worst = [...perClass[t.key]].sort((a, b) => a.f1 - b.f1)[0]
    return {
      key: t.key, name: t.label,
      f1: m.metrics.oof.macro_f1, acc: m.metrics.oof.balanced_accuracy, auc: m.metrics.oof.roc_auc,
      kappa: m.metrics.oof.cohen_kappa, pr: m.metrics.oof.pr_auc, brier: m.metrics.oof.brier,
      n: m.n, features: m.n_features, model: m.model, cv: store.meta.meta.cv, worst,
    }
  })
})
</script>

<template>
  <main class="method">
    <div class="container">
      <header class="m-head rise">
        <p class="eyebrow">Method · 方法与模型</p>
        <h1>方法与模型:从规则到证据</h1>
      </header>

      <section class="prose rise d1">
        <p v-for="(p, i) in methodIntro" :key="i" v-html="p"></p>
        <p>这一页按论文的真实工序展开:先看模型到底在学什么、和手写规则的本质区别,再沿端到端六步走一遍——模型对比、调参、过拟合与训练充分性诊断、可解释性——最后,在
          <a class="ulink" href="#" @click.prevent="whatifEl?.scrollIntoView({ behavior: 'smooth' })">What-if 实验台</a>
          上亲手驱动这个模型。</p>
      </section>

      <!-- 三任务 -->
      <section class="rise d2">
        <h2 class="m-h2">三个任务,各有真实标签</h2>
        <div class="task-grid">
          <div class="task card" v-for="d in dimensions" :key="d.key">
            <div class="task-emoji">{{ d.emoji }}</div>
            <h3>{{ d.title }}</h3>
            <p class="muted">{{ d.desc }}</p>
            <div v-if="ready" class="prior" :aria-label="d.title + ' 类别占比'">
              <span v-for="s in priorSegs(d.key)" :key="s.cls" class="prior-seg" :style="{ width: s.pct + '%' }"
                :title="s.cls + ' ' + s.pct.toFixed(1) + '%'">
                <i v-if="s.pct > 14">{{ s.cls }} {{ s.pct.toFixed(0) }}%</i>
              </span>
            </div>
          </div>
        </div>
      </section>

      <div v-if="ready" class="labs rise d3">

        <!-- LAB 01 -->
        <LabPanel no="LAB · 01" title="学出来的树 vs 人工 if-else"
          lede="决策树最终也能写成一串“如果……那么……”,它和产品经理手写的规则有什么区别?区别在于规则从哪里来、由谁决定、有没有被验证。左边是传统做法,右边是从真实标签里学出的那棵树——点开任意分支。">
          <div class="lab-split">
            <div class="straw">
              <p class="straw-t">传统测试的做法</p>
              <pre class="straw-code">if 收入 &gt; 某个数 and 年龄 &lt; 某个数:
    类型 = "激进型"     # 阈值谁定的?
elif 有房:
    类型 = "稳健型"     # 凭什么是这条?
else:
    类型 = "保守型"     # 对了吗?没人知道</pre>
              <div class="chips">
                <span class="straw-chip">无真实标签可校验</span>
                <span class="straw-chip">准确率不可量化</span>
                <span class="straw-chip">偏见被写死进规则</span>
              </div>
              <p class="lab-note">每个分支、每个阈值都是主观先验——“先有结论,再编规则”。</p>
            </div>
            <div>
              <div class="tree-top">
                <SegTabs v-model="treeTab" :options="taskTabs" small />
                <span class="mod-chip">tree_report.py</span>
              </div>
              <p class="tree-title">{{ treeRules[treeTab].title }}</p>
              <RuleTree :node="treeRules[treeTab].root" />
              <p class="lab-note">{{ treeRules.note }} “先有真实数据,再由算法反推规则”——每一条都是可检验的统计结论。实际系统中,这棵可读的树负责前端解释,精度更高的梯度提升负责后端预测。</p>
            </div>
          </div>
        </LabPanel>

        <!-- 六步流程 -->
        <section class="flow6-wrap">
          <h2 class="m-h2">端到端六步:点开每一步</h2>
          <div class="flow6" role="tablist" aria-label="端到端流程">
            <button v-for="(s, i) in pipelineSteps" :key="s.t" class="f6" :class="{ on: stepIdx === i }"
              role="tab" :aria-selected="stepIdx === i" @click="stepIdx = i">
              <span class="f6-n">{{ i + 1 }}</span><span class="f6-t">{{ s.t }}</span>
            </button>
          </div>
          <transition name="fadeup" mode="out-in">
            <div class="f6-detail card" :key="stepIdx">
              <p class="f6-d">{{ pipelineSteps[stepIdx].d }}</p>
              <span class="mod-chip dark">{{ pipelineSteps[stepIdx].mod }}</span>
            </div>
          </transition>
        </section>

        <!-- LAB 02 -->
        <LabPanel no="LAB · 02" title="同一管线下的模型对决"
          lede="逻辑回归、单棵决策树、随机森林与梯度提升在完全相同的预处理与 5 折交叉验证下对决。切换任务与指标,亲自核对“为什么主模型是 LightGBM”。"
          fig="F7_model_comparison.png" @fig="openFig('F7_model_comparison.png', '图7 · 四类模型对比')">
          <div class="cmp-ctl">
            <SegTabs v-model="cmpTask" :options="taskTabs" small />
            <SegTabs v-model="cmpMetric" :options="modelComparison.metrics.map(m => ({ key: m.key, label: m.name }))" small />
            <button class="chip-btn" :class="{ on: cmpAll }" @click="cmpAll = !cmpAll">显示全部 6 个</button>
          </div>
          <div class="viz">
            <svg :viewBox="`0 0 ${CW} ${CH}`" role="img" :aria-label="taskName(cmpTask) + ' 模型对比'">
              <g stroke="rgba(255,255,255,.08)">
                <line v-for="g in 4" :key="g" :x1="CP.l" :x2="CW - CP.r"
                  :y1="CP.t + (g - 1) * (CH - CP.t - CP.b) / 3" :y2="CP.t + (g - 1) * (CH - CP.t - CP.b) / 3" />
              </g>
              <g font-size="11" fill="#7e93a8">
                <text :x="CP.l - 8" :y="cy(cmpDomain[1]) + 4" text-anchor="end">{{ cmpDomain[1].toFixed(2) }}</text>
                <text :x="CP.l - 8" :y="cy(cmpDomain[0]) + 4" text-anchor="end">{{ cmpDomain[0].toFixed(2) }}</text>
              </g>
              <g v-for="(m, i) in cmpModels" :key="m">
                <rect :x="CP.l + i * cSlot + cSlot * 0.18" :y="cy(modelComparison.rows[cmpTask][m][cmpMetric])"
                  :width="cSlot * 0.64" :height="CH - CP.b - cy(modelComparison.rows[cmpTask][m][cmpMetric])" rx="7"
                  :fill="m === 'LightGBM' ? 'url(#cmpHot)' : 'rgba(233,208,137,.34)'"
                  :stroke="m === 'LightGBM' ? '#e9d089' : 'transparent'" stroke-width="1.5" />
                <text :x="CP.l + i * cSlot + cSlot / 2" :y="cy(modelComparison.rows[cmpTask][m][cmpMetric]) - 8"
                  text-anchor="middle" font-size="12.5" font-weight="700"
                  :fill="m === 'LightGBM' ? '#e9d089' : '#c2cfdc'">{{ modelComparison.rows[cmpTask][m][cmpMetric].toFixed(3) }}</text>
                <text :x="CP.l + i * cSlot + cSlot / 2" :y="CH - 16" text-anchor="middle" font-size="12"
                  :fill="m === 'LightGBM' ? '#e9d089' : '#8da2b5'">{{ m }}</text>
              </g>
              <defs>
                <linearGradient id="cmpHot" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stop-color="#efd89a" /><stop offset="1" stop-color="#9a6c22" />
                </linearGradient>
              </defs>
            </svg>
            <p class="viz-cap">{{ taskName(cmpTask) }} · {{ metricName }} · 5 折 OOF(paper/tables/model_comparison_*.csv)</p>
          </div>
          <p class="lab-note">两条规律:① 素养与风险上,集成模型(随机采样投票的随机森林、逐轮纠错的梯度提升)明显优于单棵树;② 逻辑回归在韧性上已相当强——韧性信号高度线性可分,但它在素养 / 风险上明显逊于树模型。{{ cmpAll ? ' ' + modelComparison.footnote : '' }}</p>
        </LabPanel>

        <!-- LAB 03 -->
        <LabPanel no="LAB · 03" title="调参实验台:深度是“扫”出来的,不是拍出来的"
          lede="把决策树最大深度从 3 一路扫到“不限制”,每档跑一遍 5 折交叉验证宏 F1(阴影为 ±1 标准差)。把鼠标沿曲线滑动,找一找峰值在哪。">
          <SegTabs v-model="dpTask" :options="taskTabs" small />
          <div class="viz" style="margin-top:12px">
            <svg :viewBox="`0 0 ${DW} ${DH}`" role="img" :aria-label="taskName(dpTask) + ' 深度扫描曲线'">
              <g stroke="rgba(255,255,255,.08)">
                <line v-for="g in 4" :key="g" :x1="DP.l" :x2="DW - DP.r"
                  :y1="DP.t + (g - 1) * (DH - DP.t - DP.b) / 3" :y2="DP.t + (g - 1) * (DH - DP.t - DP.b) / 3" />
              </g>
              <g font-size="11" fill="#7e93a8">
                <text :x="DP.l - 8" :y="dy(dpDomain[1]) + 4" text-anchor="end">{{ dpDomain[1].toFixed(3) }}</text>
                <text :x="DP.l - 8" :y="dy(dpDomain[0]) + 4" text-anchor="end">{{ dpDomain[0].toFixed(3) }}</text>
              </g>
              <polygon :points="dpBand" fill="rgba(233,208,137,.13)" />
              <polyline :points="dpLine" fill="none" stroke="#e9d089" stroke-width="2.5" stroke-linejoin="round" />
              <line :x1="dx(dpBestIdx)" :x2="dx(dpBestIdx)" :y1="DP.t" :y2="DH - DP.b"
                stroke="rgba(111,211,167,.55)" stroke-dasharray="4 4" />
              <g v-for="(d, i) in depthScan.axis" :key="d">
                <circle :cx="dx(i)" :cy="dy(dp.f1[i])"
                  :r="i === dpBestIdx ? 6.5 : (dpHover === i ? 5.5 : 3)"
                  :fill="i === dpBestIdx ? '#6fd3a7' : '#e9d089'" />
                <text :x="dx(i)" :y="DH - 12" text-anchor="middle" font-size="11.5"
                  :fill="i === dpBestIdx ? '#6fd3a7' : (dpHover === i ? '#e9d089' : '#8da2b5')">{{ d === 99 ? '∞' : d }}</text>
                <rect :x="dx(i) - 20" y="0" width="40" :height="DH" fill="transparent" style="cursor:pointer"
                  @mouseenter="dpHover = i" @click="dpHover = i" />
              </g>
              <text :x="dx(dpBestIdx)" :y="DP.t + 12" text-anchor="middle" font-size="12" fill="#6fd3a7" font-weight="700">
                d={{ dp.best }} 最优</text>
            </svg>
            <p class="viz-cap">x 轴为最大深度(∞ = 不限制)· y 轴为 CV 宏 F1(paper/tables/tuning_depth_*.csv)</p>
          </div>
          <div class="readouts">
            <div class="ro"><div class="k">最优深度</div><div class="v green">{{ dp.best }}</div></div>
            <div class="ro"><div class="k">对应宏 F1</div><div class="v gold">{{ dp.f1[dpBestIdx].toFixed(3) }}</div></div>
            <div class="ro" v-if="dpHover >= 0"><div class="k">深度 {{ depthScan.axis[dpHover] === 99 ? '∞' : depthScan.axis[dpHover] }}</div>
              <div class="v">{{ dp.f1[dpHover].toFixed(3) }}</div></div>
          </div>
          <p class="lab-note">{{ dpNote[dpTask] }} 三个任务最终选定:素养 6 · 风险 4 · 韧性 8(同时固定类别权重平衡、每叶 ≥ 20 样本)。{{ depthScan.rfGrid }}</p>
        </LabPanel>

        <!-- LAB 04 -->
        <LabPanel no="LAB · 04" title="过拟合诊断:训练分与测试分隔多远?"
          lede="75 / 25 分层留出,空心点是训练集宏 F1,实心点是测试集——两点距离就是过拟合程度。">
          <SegTabs v-model="ofTask" :options="taskTabs" small />
          <div class="viz" style="margin-top:12px">
            <svg viewBox="0 0 660 190" role="img" :aria-label="taskName(ofTask) + ' 过拟合差距'">
              <g v-for="(r, i) in ofRows" :key="r.model">
                <text x="14" :y="44 + i * 50" font-size="13" fill="#c2cfdc">{{ r.model }}</text>
                <line x1="170" x2="550" :y1="40 + i * 50" :y2="40 + i * 50" stroke="rgba(255,255,255,.1)" />
                <line :x1="ofX(r.test)" :x2="ofX(r.train)" :y1="40 + i * 50" :y2="40 + i * 50"
                  stroke="rgba(233,208,137,.6)" stroke-width="3" />
                <circle :cx="ofX(r.train)" :cy="40 + i * 50" r="7" fill="none" stroke="#e9d089" stroke-width="2.5" />
                <circle :cx="ofX(r.test)" :cy="40 + i * 50" r="7" fill="#6fd3a7" />
                <text :x="ofX(r.train) + 14" :y="44 + i * 50" font-size="12" fill="#e9d089">训 {{ r.train.toFixed(3) }}</text>
                <text :x="ofX(r.test) - 14" :y="44 + i * 50" font-size="12" fill="#6fd3a7" text-anchor="end">测 {{ r.test.toFixed(3) }}</text>
                <text x="640" :y="44 + i * 50" font-size="12.5" font-weight="700" text-anchor="end"
                  :fill="(r.train - r.test) >= 0.05 ? '#f0907a' : '#8ee0b8'">Δ {{ (r.train - r.test).toFixed(3) }}</text>
              </g>
            </svg>
            <p class="viz-cap">训练 vs 测试宏 F1(决策树与随机森林共用同一划分,保证可比)</p>
          </div>
          <p class="lab-note">经深度与叶子约束后,单棵决策树几乎不过拟合(Δ 0.001–0.027);梯度提升在素养 / 风险上 Δ 达 0.05–0.09——Boosting 会更紧地贴合训练集,但它的<b>测试</b>成绩仍是最高的,故被选作主模型。更重要的结论:三任务的成绩差异主要来自<b>标签本身的可学习性</b>(韧性 &gt; 素养 ≈ 风险),而非过拟合。</p>
        </LabPanel>

        <!-- LAB 05 -->
        <LabPanel no="LAB · 05" title="学习曲线:数据够不够?"
          lede="深度曲线诊断“学过头”,学习曲线诊断“学不饱”——再多给数据,验证成绩还能不能涨?切换任务,看三条曲线的末端形态。">
          <div class="cmp-ctl">
            <SegTabs v-model="lcTask" :options="taskTabs" small />
            <span class="slope-chip" :class="{ hot: learning.slopes[lcTask] > 0.01 }">
              末段斜率 {{ learning.slopes[lcTask] > 0 ? '+' : '' }}{{ learning.slopes[lcTask] }}</span>
          </div>
          <button class="lc-fig" @click="openFig(learning.figures[lcTask], '图T4 · 学习曲线(' + taskName(lcTask) + ')')">
            <img :src="fig(learning.figures[lcTask])" :alt="'学习曲线 · ' + taskName(lcTask)" loading="lazy" />
            <span>点击放大 · 论文原图</span>
          </button>
          <p class="lab-note">{{ learning.note }}</p>
        </LabPanel>

        <!-- LAB 06 -->
        <LabPanel no="LAB · 06" title="置换重要性:打乱谁,模型最受伤?"
          lede="把某个特征整列随机打乱、看分数掉多少——掉得越多越重要,且与具体模型无关。点按任意条目查看原始题面(须线为 ±1 标准差)。"
          fig="F11_importance.png" @fig="openFig('F11_importance.png', '图11 · 置换重要性')">
          <SegTabs v-model="impTask" :options="taskTabs" small @update:modelValue="impSel = 0" />
          <div class="viz" style="margin-top:12px">
            <svg viewBox="0 0 660 296" role="img" :aria-label="taskName(impTask) + ' 置换重要性'">
              <g v-for="(r, i) in impRows" :key="r.field" style="cursor:pointer"
                @click="impSel = i" @mouseenter="impSel = i">
                <text x="150" :y="34 + i * 35" font-size="12.5" text-anchor="end"
                  :fill="impSel === i ? '#e9d089' : '#c2cfdc'">{{ fieldName(r.field) }}</text>
                <rect x="162" :y="22 + i * 35" :width="(r.imp / impMax) * 420" height="17" rx="5"
                  :fill="impSel === i ? 'url(#impHot)' : 'rgba(233,208,137,.36)'" />
                <line :x1="162 + ((r.imp - r.std) / impMax) * 420" :x2="162 + ((r.imp + r.std) / impMax) * 420"
                  :y1="30.5 + i * 35" :y2="30.5 + i * 35" stroke="#fff" stroke-width="1.6" opacity=".65" />
                <line :x1="162 + ((r.imp - r.std) / impMax) * 420" :x2="162 + ((r.imp - r.std) / impMax) * 420"
                  :y1="26 + i * 35" :y2="35 + i * 35" stroke="#fff" stroke-width="1.6" opacity=".65" />
                <line :x1="162 + ((r.imp + r.std) / impMax) * 420" :x2="162 + ((r.imp + r.std) / impMax) * 420"
                  :y1="26 + i * 35" :y2="35 + i * 35" stroke="#fff" stroke-width="1.6" opacity=".65" />
                <text :x="170 + ((r.imp + r.std) / impMax) * 420" :y="35 + i * 35" font-size="12"
                  fill="#8da2b5">{{ r.imp.toFixed(3) }}</text>
              </g>
              <defs>
                <linearGradient id="impHot" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0" stop-color="#9a6c22" /><stop offset="1" stop-color="#efd89a" />
                </linearGradient>
              </defs>
            </svg>
            <p class="viz-cap">Top 8 · 梯度提升(paper/tables/importance_*.csv)</p>
          </div>
          <div class="dist-read"><b>{{ fieldQ(impRows[impSel].field) }}</b> · 打乱后宏 F1 平均下降 {{ impRows[impSel].imp.toFixed(3) }}。</div>
          <p class="lab-note">{{ importanceTop.note }} 财务满意度、收入、信用自评与投资 / 退休参与贯穿三种画像——与数据页 LAB·05 的相关性先验相互印证。</p>
        </LabPanel>

        <!-- LAB 07 -->
        <LabPanel no="LAB · 07" title="混淆矩阵:错分都流向了哪里?"
          lede="行是真实档位,列是模型预测(全量 5 折 OOF)。颜色越亮,该真实档位流向该预测的比例越高——点按任意格子读取人数与占比。">
          <SegTabs v-model="cmTask" :options="taskTabs" small @update:modelValue="cmSel = { i: 0, j: 0 }" />
          <div class="cm-wrap" style="margin-top:14px">
            <div class="cm-grid" :style="{ gridTemplateColumns: `90px repeat(${cm.classes.length}, 1fr)` }">
              <span class="cm-corner faint2">真 \ 预测</span>
              <span v-for="c in cm.classes" :key="'h' + c" class="cm-h">{{ c }}</span>
              <template v-for="(row, i) in cm.m" :key="'r' + i">
                <span class="cm-h row">{{ cm.classes[i] }}</span>
                <button v-for="(v, j) in row" :key="i + '-' + j" class="cm-cell"
                  :class="{ on: cmSel.i === i && cmSel.j === j, diag: i === j }"
                  :style="{ '--a': (v / cmRowSum[i]) }"
                  @click="cmSel = { i, j }">
                  <b>{{ (v / cmRowSum[i] * 100).toFixed(0) }}%</b>
                  <span>{{ v.toLocaleString() }}</span>
                </button>
              </template>
            </div>
            <div class="dist-read cm-read">
              真实「{{ cm.classes[cmCell.i] }}」中,有 <b>{{ cmCell.v.toLocaleString() }}</b> 人
              ({{ cmCell.pct.toFixed(1) }}%)被预测为「{{ cm.classes[cmCell.j] }}」
              <template v-if="cmCell.i === cmCell.j">——这是该档位的召回率。</template>
              <template v-else>。</template>
            </div>
          </div>
          <p class="lab-note">素养与风险的错分集中在<b>相邻档位</b>之间(“中”与两侧互混、“平衡”向两端流失),“中间档”召回最低——梯度提升下其 F1 也仅 0.323;而韧性二分类对角线高度集中。这给产品的提示:对“中等素养”人群应更谨慎,最好再用客观题复核。</p>
        </LabPanel>
      </div>

      <!-- 成绩单 -->
      <section class="rise" v-if="ready">
        <h2 class="m-h2">主模型成绩单(全量 5 折 OOF)</h2>
        <p class="muted m-sub">每个维度由 <strong>LightGBM 梯度提升</strong>主模型完成,并做 isotonic 概率校准;以下数字直接读自随站发布的 <code>model.json</code>。</p>
        <div class="stat-grid">
          <div class="stat card" v-for="s in stats" :key="s.key">
            <h3>{{ s.name }}</h3>
            <div class="stat-nums">
              <div><b>{{ s.f1.toFixed(3) }}</b><span class="faint">宏 F1</span></div>
              <div><b>{{ s.acc.toFixed(3) }}</b><span class="faint">平衡准确率</span></div>
              <div><b>{{ s.auc.toFixed(3) }}</b><span class="faint">ROC-AUC</span></div>
            </div>
            <div class="stat-nums sub">
              <div><b>{{ s.kappa.toFixed(3) }}</b><span class="faint">Cohen κ</span></div>
              <div><b>{{ s.pr.toFixed(3) }}</b><span class="faint">PR-AUC</span></div>
              <div v-if="s.brier !== undefined"><b>{{ s.brier.toFixed(3) }}</b><span class="faint">Brier</span></div>
              <div v-else><b>—</b><span class="faint">Brier</span></div>
            </div>
            <p class="stat-foot faint">{{ s.model }} · {{ s.cv }} · 样本 {{ s.n.toLocaleString() }} · 特征 {{ s.features }}</p>
            <p class="stat-foot faint">最难类别:「{{ s.worst.cls }}」F1 {{ s.worst.f1.toFixed(3) }}(召回 {{ s.worst.r.toFixed(2) }})</p>
          </div>
        </div>
        <p class="muted small">可预测性呈清晰层次:<strong>韧性 &gt; 素养 ≈ 风险</strong>。韧性贴近可观测的资源约束与现金流压力;素养是受教育、经验与金融参与共同影响的潜在构念;风险是单题自报、主观噪声更大——但三者都显著高于随机。韧性的 Brier 仅 0.114,概率校准良好,因此可以放心把 P(韧性充足) 直接换算成 0–100 的韧性分。</p>
      </section>

      <!-- LAB 08 What-if -->
      <div ref="whatifEl" id="whatif" class="rise" style="margin-top:26px">
        <WhatIfLab />
      </div>

      <section class="src-box rise">
        <p><strong>数据来源:</strong><a :href="dataSource.url" target="_blank" rel="noopener" class="ulink">{{ dataSource.name }}</a></p>
        <p class="faint disc">{{ disclaimer }}</p>
        <div class="src-cta">
          <RouterLink to="/quiz" class="btn btn-primary">开始测试 →</RouterLink>
          <button class="btn btn-ghost" @click="router.push('/data')">回到数据分析</button>
        </div>
      </section>
    </div>

    <Lightbox :src="lbSrc" :caption="lbCap" @close="lbSrc = ''" />
  </main>
</template>

<style scoped>
.method{padding:50px 0 20px}
.m-head{margin-bottom:26px}
.m-head h1{font-size:clamp(1.9rem,4.5vw,2.7rem);margin-top:6px}
.prose{max-width:68ch;font-size:1.12rem;line-height:1.9}
.prose p{margin-bottom:14px;color:var(--ink-soft)}
.prose :deep(strong){color:var(--ink)}

.m-h2{font-size:1.6rem;margin:48px 0 10px}
.m-sub{max-width:66ch;margin-bottom:20px}
.m-sub code,.small code{background:var(--paper-2);padding:.1em .4em;border-radius:6px;font-size:.9em}
.ulink{text-decoration:underline;text-underline-offset:3px;color:var(--gold)}

.task-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.task{padding:24px 22px}
.task-emoji{font-size:1.6rem;margin-bottom:8px}
.task h3{font-size:1.2rem;margin-bottom:8px}
.task p{font-size:.95rem;line-height:1.7}
.prior{display:flex;height:26px;border-radius:8px;overflow:hidden;margin-top:14px;border:1px solid var(--line)}
.prior-seg{display:grid;place-items:center;background:#dcc98f}
.prior-seg:nth-child(2){background:#a9c4de}
.prior-seg:nth-child(3){background:#9ad2b4}
.prior-seg i{font-style:normal;font-size:.72rem;font-weight:700;color:#23303d;white-space:nowrap}

.labs{display:flex;flex-direction:column;gap:26px;margin-top:34px}

/* LAB 01 */
.straw{padding:18px 18px 16px;border-radius:14px;background:rgba(240,144,122,.07);
  border:1px dashed rgba(240,144,122,.45)}
.straw-t{font-weight:700;color:#f3b3a2;margin-bottom:10px}
.straw-code{font-size:.82rem;line-height:1.7;color:var(--on-dark-soft);background:rgba(8,14,21,.5);
  border-radius:10px;padding:12px 14px;overflow:auto;margin-bottom:12px;font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
.straw-chip{padding:.32em .8em;border-radius:999px;font-size:.8rem;font-weight:600;color:#f3b3a2;
  background:rgba(240,144,122,.12);border:1px solid rgba(240,144,122,.4)}
.tree-top{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.tree-title{font-weight:700;color:#fff;margin-bottom:10px}
.mod-chip{font-size:.74rem;font-weight:700;letter-spacing:.04em;padding:.28em .7em;border-radius:8px;
  color:var(--gold-1);background:rgba(233,208,137,.1);border:1px solid rgba(233,208,137,.35);
  font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
.mod-chip.dark{color:var(--gold-3);background:var(--gold-soft);border-color:var(--gold-2)}

/* 六步 */
.flow6-wrap{margin-top:10px}
.flow6{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}
.f6{display:flex;flex-direction:column;align-items:flex-start;gap:4px;padding:14px 14px 12px;border-radius:var(--r);
  background:var(--card);border:1.5px solid var(--line);transition:all .22s var(--ease);text-align:left}
.f6:hover{border-color:var(--gold);transform:translateY(-2px)}
.f6.on{border-color:var(--gold);background:linear-gradient(160deg,var(--gold-soft),var(--card));box-shadow:var(--shadow)}
.f6-n{font-family:var(--serif);font-weight:900;color:var(--gold);font-size:1.2rem;line-height:1}
.f6-t{font-weight:700;font-size:.92rem}
.f6-detail{margin-top:14px;padding:20px 24px;display:flex;align-items:center;gap:18px;justify-content:space-between;flex-wrap:wrap}
.f6-d{max-width:66ch;line-height:1.8;color:var(--ink-soft)}

/* LAB 02 */
.cmp-ctl{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:12px}

/* LAB 05 */
.slope-chip{font-size:.84rem;font-weight:700;padding:.35em .9em;border-radius:999px;
  color:#8ee0b8;background:rgba(111,211,167,.13);border:1px solid rgba(111,211,167,.4)}
.slope-chip.hot{color:#f3b3a2;background:rgba(240,144,122,.12);border-color:rgba(240,144,122,.4)}
.lc-fig{display:block;width:100%;border-radius:14px;overflow:hidden;background:#fffdf8;padding:10px;
  border:1px solid rgba(255,255,255,.16);transition:transform .25s var(--ease)}
.lc-fig:hover{transform:translateY(-2px)}
.lc-fig img{width:100%;height:auto;max-height:330px;object-fit:contain;border-radius:8px}
.lc-fig span{display:block;font-size:.78rem;color:#6b7888;padding:6px 0 2px;text-align:center}

/* LAB 07 */
.cm-grid{display:grid;gap:7px;align-items:stretch}
.cm-corner{font-size:.74rem;align-self:center}
.faint2{color:var(--on-dark-faint)}
.cm-h{display:grid;place-items:center;font-size:.86rem;font-weight:700;color:var(--on-dark-soft);padding:4px 0}
.cm-h.row{justify-items:end;padding-right:8px}
.cm-cell{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;
  padding:13px 6px;border-radius:12px;transition:all .2s var(--ease);
  background:rgba(233,208,137,calc(.06 + var(--a) * .58));border:1px solid rgba(233,208,137,.25)}
.cm-cell.diag{border-color:rgba(111,211,167,.55)}
.cm-cell:hover{transform:translateY(-2px)}
.cm-cell.on{outline:2px solid #fff;outline-offset:-1px}
.cm-cell b{font-family:var(--serif);font-size:1.05rem;color:#fff}
.cm-cell span{font-size:.7rem;color:rgba(255,255,255,.72);font-variant-numeric:tabular-nums}
.cm-read{margin-top:12px}
.dist-read{margin-top:14px;padding:13px 16px;border-radius:12px;font-size:.92rem;line-height:1.7;
  background:rgba(233,208,137,.1);border:1px solid rgba(233,208,137,.3);color:var(--on-dark)}
.dist-read b{color:var(--gold-1)}

/* 成绩单 */
.stat-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.stat{padding:24px 22px}
.stat h3{font-size:1.25rem}
.stat-nums{display:flex;gap:22px;margin:14px 0 4px}
.stat-nums.sub{margin-top:2px}
.stat-nums.sub b{font-size:1.2rem;color:var(--ink-soft)}
.stat-nums b{font-family:var(--serif);font-size:1.85rem;color:var(--jade-deep);display:block;line-height:1.15}
.stat-nums span{font-size:.78rem}
.stat-foot{font-size:.82rem;border-top:1px solid var(--line);padding-top:9px;margin-top:9px}
.stat-foot+.stat-foot{border-top:none;padding-top:0;margin-top:4px}
.small{max-width:74ch;margin-top:18px;font-size:.95rem;line-height:1.75}

.src-box{margin-top:44px;padding:28px 30px;background:var(--card);border:1px solid var(--line);border-radius:var(--r-lg)}
.disc{margin-top:10px;font-size:.88rem;line-height:1.7}
.src-cta{display:flex;gap:12px;margin-top:18px;flex-wrap:wrap}

.fadeup-enter-active{transition:all .28s var(--ease)}
.fadeup-enter-from{opacity:0;transform:translateY(8px)}
.fadeup-leave-active{transition:all .15s var(--ease)}
.fadeup-leave-to{opacity:0}

@media (max-width:880px){
  .task-grid,.stat-grid{grid-template-columns:1fr}
  .flow6{grid-template-columns:repeat(3,1fr)}
}
@media (max-width:560px){.flow6{grid-template-columns:repeat(2,1fr)}}
</style>
