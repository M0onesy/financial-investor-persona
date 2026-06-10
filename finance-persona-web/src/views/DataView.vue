<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { store, loadMeta } from '../store.js'
import { facts, dataSource } from '../data/content.js'
import {
  labelRules, big5, corrPairs, trend, sampleNotes,
} from '../data/research.js'
import LabPanel from '../components/labs/LabPanel.vue'
import SegTabs from '../components/labs/SegTabs.vue'
import Lightbox from '../components/labs/Lightbox.vue'

const router = useRouter()
const ready = ref(false)
const fig = (name) => import.meta.env.BASE_URL + 'figures/' + name
onMounted(async () => { try { await loadMeta() } catch {} ready.value = true })

/* ── 灯箱 ── */
const lbSrc = ref(''); const lbCap = ref('')
function openFig(name, cap) { lbSrc.value = fig(name); lbCap.value = cap || '' }

/* ── LAB 01 数据底盘 ── */
const yearRows = computed(() => {
  const by = store.meta?.tasks?.literacy?.n_by_year || {}
  const years = Object.keys(by).sort()
  const max = Math.max(1, ...years.map(y => by[y]))
  return years.map(y => ({ y, n: by[y], h: by[y] / max }))
})
const featSections = computed(() => {
  const fs = store.meta?.features || []
  const m = new Map()
  fs.forEach(f => m.set(f.section, (m.get(f.section) || 0) + 1))
  return [...m.entries()].map(([name, n]) => ({ name, n }))
})
const sampleN = computed(() => store.meta?.meta?.sample_n || 160967)
const resN = computed(() => store.meta?.meta?.resilience_n || 120441)

/* ── LAB 02 标签构造实验台 ── */
const labelTab = ref('literacy')
const labelTabs = [
  { key: 'literacy', label: '金融素养' },
  { key: 'risk', label: '风险偏好' },
  { key: 'resilience', label: '财务韧性' },
]
// 素养:五题三态
const litStates = ref({ M6: 1, M7: 1, M8: 0, M9: 1, M10: 0 }) // 1 对 / 0 错 / -1 不知道
const litCount = computed(() => Object.values(litStates.value).filter(v => v === 1).length)
const litBand = computed(() => labelRules.literacy.bands.find(b => b.test(litCount.value)))
function setLit(id, v) { litStates.value = { ...litStates.value, [id]: v } }
// 风险:J2 1–10
const j2 = ref(6)
const riskBand = computed(() => labelRules.risk.bands.find(b => j2.value >= b.lo && j2.value <= b.hi))
const sliderStyle = (v, min, max) => ({ '--p': ((v - min) / (max - min)) * 100 + '%' })
// 韧性:四组件
const resSel = ref({ J20: 0, J5: 0, J4: 2, G20: 1 }) // 各组件选项下标
const resScore = computed(() => {
  let s = 0
  labelRules.resilience.components.forEach(c => { s += c.weight * c.opts[resSel.value[c.field]].v })
  return Math.round(s * 100)
})
const resBand = computed(() => (resScore.value >= labelRules.resilience.threshold ? '韧性充足' : '脆弱'))
function setRes(field, i) { resSel.value = { ...resSel.value, [field]: i } }

/* ── LAB 03 真实分布 ── */
const distTasks = computed(() => {
  const t = store.meta?.tasks; if (!t) return []
  const order = { literacy: ['低', '中', '高'], risk: ['保守', '平衡', '进取'], resilience: ['脆弱', '韧性充足'] }
  return ['literacy', 'risk', 'resilience'].map(k => ({
    key: k, name: t[k].name, n: t[k].n,
    segs: order[k].map(c => ({ cls: c, pct: (t[k].class_prior[c] || 0) * 100, count: Math.round((t[k].class_prior[c] || 0) * t[k].n) })),
  }))
})
const distSel = ref(null) // {task, cls, pct, count}
function pickSeg(task, s) { distSel.value = { task, ...s } }

/* ── LAB 04 跨年趋势 ── */
const TW = 660; const TH = 300; const TP = { l: 46, r: 48, t: 16, b: 30 }
const tX = (i) => TP.l + (i * (TW - TP.l - TP.r)) / (trend.years.length - 1)
const yBig = (v) => TP.t + (1 - (v - 2.5) / (3.3 - 2.5)) * (TH - TP.t - TP.b)
const yFrag = (v) => TP.t + (1 - (v - 28) / (43 - 28)) * (TH - TP.t - TP.b)
const showBig = ref(true); const showFrag = ref(true)
const trendIdx = ref(5)
const bigPts = computed(() => trend.big5Mean.map((v, i) => `${tX(i)},${yBig(v)}`).join(' '))
const fragPts = computed(() => trend.fragilityPct
  .map((v, i) => (v == null ? null : `${tX(i)},${yFrag(v)}`)).filter(Boolean).join(' '))

/* ── LAB 05 相关性 ── */
const corrSel = ref(0)

/* ── LAB 06 九宫格 ── */
const litOrder = ['高', '中', '低']; const riskOrder = ['保守', '平衡', '进取']
const gridCells = computed(() => {
  const g = store.meta?.persona_grid; if (!g) return []
  const out = []
  for (const lit of litOrder) for (const risk of riskOrder) {
    const p = g[`${lit}|${risk}`]; if (p) out.push({ ...p, lit, risk })
  }
  return out
})
const gridTop = computed(() => [...gridCells.value].sort((a, b) => b.pct - a.pct).slice(0, 3))
const gridSel = ref(null)

/* ── 图集 ── */
const archive = [
  { f: 'F15_class_distribution.png', t: '图15 · 三维度真实分布' },
  { f: 'F16_resilience_score.png', t: '图16 · 韧性分分布与阈值' },
  { f: 'F13_trend.png', t: '图13 · 2009–2024 跨年趋势' },
  { f: 'F2_big5_correct.png', t: '图2 · Big-5 各题正确率' },
  { f: 'F5_correlation.png', t: '图5 · 关键变量相关性' },
  { f: 'F14_persona_grid.png', t: '图14 · 九宫格人格分布' },
]
</script>

<template>
  <main class="data">
    <div class="container">
      <header class="d-head rise">
        <p class="eyebrow">Data · 数据分析</p>
        <h1>把数据全景摆上实验台</h1>
        <p class="muted">这一页不止于看图——六座可操作的实验台,带你从样本底盘、标签构造、真实分布,一路走到趋势与九宫格。每个数字都来自 NFCS 2009–2024 真实样本与论文产物。</p>
      </header>

      <div class="facts rise d1">
        <div class="fact" v-for="f in facts" :key="f.l">
          <div class="fact-n">{{ f.n }}</div><div class="fact-l faint">{{ f.l }}</div>
        </div>
      </div>

      <div v-if="ready" class="labs">

        <!-- ───────── LAB 01 数据底盘 ───────── -->
        <LabPanel no="LAB · 01" title="数据底盘:六波样本与 28 个特征"
          lede="2009–2024 六个调查波次合并为统一口径;素养 / 风险任务使用全部 160,967 行,韧性任务因 2009 缺两道组件题而为 120,441 行。">
          <div class="lab-split">
            <div>
              <p class="ctl-h">任务样本量</p>
              <div class="base-rows">
                <div class="base-row">
                  <span class="nm">素养 / 风险</span>
                  <div class="base-track"><div class="base-fill" style="width:100%"></div></div>
                  <b>{{ sampleN.toLocaleString() }}</b>
                </div>
                <div class="base-row">
                  <span class="nm">财务韧性</span>
                  <div class="base-track"><div class="base-fill alt" :style="{ width: (resN / sampleN * 100) + '%' }"></div></div>
                  <b>{{ resN.toLocaleString() }}</b>
                </div>
              </div>
              <p class="lab-note">{{ sampleNotes.resilienceWhy }}</p>
              <p class="ctl-h">28 个输入特征的构成</p>
              <div class="chips">
                <span class="feat-chip" v-for="s in featSections" :key="s.name">{{ s.name }} <b>{{ s.n }}</b></span>
              </div>
              <p class="lab-note">{{ sampleNotes.investorMerge }}</p>
            </div>
            <div class="viz">
              <svg viewBox="0 0 640 250" role="img" aria-label="各调查波次样本量柱状图">
                <g v-for="(r, i) in yearRows" :key="r.y">
                  <rect :x="34 + i * 100" :y="214 - r.h * 168" width="58" :height="r.h * 168" rx="6"
                    fill="url(#goldbar)" opacity=".92" />
                  <text :x="63 + i * 100" y="236" text-anchor="middle" fill="#a9b8c8" font-size="14">{{ r.y }}</text>
                  <text :x="63 + i * 100" :y="206 - r.h * 168" text-anchor="middle" fill="#e9d089" font-size="13"
                    font-weight="600">{{ (r.n / 10000).toFixed(1) }}万</text>
                </g>
                <line x1="22" y1="214" x2="618" y2="214" stroke="rgba(255,255,255,.18)" />
                <defs>
                  <linearGradient id="goldbar" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0" stop-color="#e9d089" /><stop offset="1" stop-color="#9a6c22" />
                  </linearGradient>
                </defs>
              </svg>
              <p class="viz-cap">各波次样本量(来自 model-meta.json · n_by_year)</p>
            </div>
          </div>
        </LabPanel>

        <!-- ───────── LAB 02 标签构造 ───────── -->
        <LabPanel no="LAB · 02" title="标签构造实验台:亲手算出三个真实标签"
          lede="模型学习的对象不是任何主观打分,而是下面三条客观规则。动手改一改,看每个标签如何从真实作答中算出来。">
          <SegTabs v-model="labelTab" :options="labelTabs" />

          <!-- 素养 -->
          <div v-if="labelTab === 'literacy'" class="lab-split label-pane">
            <div>
              <p class="ctl-h">Big-5 五道客观题 · 模拟作答</p>
              <div class="b5-rows">
                <div class="b5-row" v-for="q in big5" :key="q.id">
                  <div class="b5-meta">
                    <b>{{ q.id }} · {{ q.topic }}</b>
                    <span class="b5-hint">{{ q.hint }}</span>
                    <span class="b5-stat">真实正确率 {{ q.correct }}% · 不知道 {{ q.dk }}%</span>
                  </div>
                  <div class="b5-btns" role="group" :aria-label="q.topic + ' 作答'">
                    <button class="chip-btn" :class="{ on: litStates[q.id] === 1 }" @click="setLit(q.id, 1)">答对</button>
                    <button class="chip-btn" :class="{ on: litStates[q.id] === 0 }" @click="setLit(q.id, 0)">答错</button>
                    <button class="chip-btn" :class="{ on: litStates[q.id] === -1 }" @click="setLit(q.id, -1)">不知道</button>
                  </div>
                </div>
              </div>
              <p class="lab-note">{{ labelRules.literacy.note }}</p>
            </div>
            <div>
              <div class="readouts">
                <div class="ro"><div class="k">答对题数</div><div class="v gold">{{ litCount }} / 5</div></div>
                <div class="ro"><div class="k">素养标签</div><div class="v">{{ litBand.name }}</div></div>
              </div>
              <p class="ctl-h">档位规则(0–2 低 · 3 中 · 4–5 高)</p>
              <div class="band-rail" role="img" aria-label="素养档位">
                <div v-for="b in labelRules.literacy.bands" :key="b.name"
                  class="band" :class="{ on: litBand.name === b.name }">
                  <b>{{ b.name }}</b><span>{{ b.range }}</span>
                </div>
              </div>
              <p class="lab-note">阈值依据:文献以“答对四题及以上”为扎实素养、“两题及以下”为薄弱;美国成年人均值约 2.9 题,该划分让高 / 低两端均衡、“中”间带较小。</p>
            </div>
          </div>

          <!-- 风险 -->
          <div v-else-if="labelTab === 'risk'" class="lab-split label-pane">
            <div>
              <p class="ctl-h">J2 · 自报投资风险意愿(1–10)</p>
              <div class="slider">
                <div class="s-top"><span class="nm">愿意承担的风险</span><span class="val">{{ j2 }}</span></div>
                <input class="rg" type="range" min="1" max="10" step="1" v-model.number="j2"
                  :style="sliderStyle(j2, 1, 10)" aria-label="自报风险意愿 1 到 10" />
              </div>
              <p class="lab-note">风险标签直接来自受访者本人的 1–10 自报。Grable–Schumm 指出单题自报存在信度上限——因此论文把风险模型解释为“对该自报标签的最佳近似”,而非对稳定风险人格的完全测量。</p>
            </div>
            <div>
              <div class="readouts">
                <div class="ro"><div class="k">自报分值</div><div class="v gold">{{ j2 }}</div></div>
                <div class="ro"><div class="k">风险标签</div><div class="v">{{ riskBand.name }}</div></div>
              </div>
              <p class="ctl-h">三段式划分</p>
              <div class="band-rail">
                <div v-for="b in labelRules.risk.bands" :key="b.name"
                  class="band" :class="{ on: riskBand.name === b.name }">
                  <b>{{ b.name }}</b><span>{{ b.range }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 韧性 -->
          <div v-else class="lab-split label-pane">
            <div>
              <p class="ctl-h">四个组件 · 按论文权重合成</p>
              <div class="res-rows">
                <div class="res-row" v-for="c in labelRules.resilience.components" :key="c.field">
                  <div class="res-meta"><b>{{ c.name }}</b><span class="w">权重 {{ c.weight }}</span>
                    <span class="b5-hint">{{ c.q }}</span></div>
                  <div class="chips">
                    <button v-for="(o, i) in c.opts" :key="o.label" class="chip-btn"
                      :class="{ on: resSel[c.field] === i }" @click="setRes(c.field, i)">{{ o.label }}</button>
                  </div>
                </div>
              </div>
            </div>
            <div>
              <div class="readouts">
                <div class="ro"><div class="k">韧性分(0–100)</div><div class="v gold">{{ resScore }}</div></div>
                <div class="ro"><div class="k">韧性标签</div>
                  <div class="v" :class="resBand === '韧性充足' ? 'green' : 'red'">{{ resBand }}</div></div>
              </div>
              <p class="ctl-h">分数轨道(50 为界)</p>
              <div class="gauge" role="img" :aria-label="'韧性分 ' + resScore">
                <div class="gauge-fill" :style="{ width: resScore + '%' }"></div>
                <span class="gauge-mark" style="left:50%"></span>
                <span class="gauge-num" :style="{ left: 'min(max(' + resScore + '%, 6%), 94%)' }">{{ resScore }}</span>
              </div>
              <p class="lab-note">score = 100 × ( <b>0.50</b>·应急筹资 + <b>0.20</b>·应急储蓄 + <b>0.15</b>·账单压力 + <b>0.15</b>·医疗欠款ʳᵉᵛ )。应急筹资权重最高——“30 天能否凑出 2,000 美元”是文献中最具代表性的脆弱性指标。</p>
            </div>
          </div>
        </LabPanel>

        <!-- ───────── LAB 03 真实分布 ───────── -->
        <LabPanel no="LAB · 03" title="三个维度的真实分布"
          lede="点按任意分段,查看该档位在真实样本中的人数。三个任务都存在明显的类别不均衡——这正是后续评估坚持用“宏 F1”的原因。"
          fig="F15_class_distribution.png" @fig="openFig('F15_class_distribution.png', '图15 · 三维度真实分布')">
          <div class="dist-rows">
            <div class="dist-row" v-for="t in distTasks" :key="t.key">
              <div class="dist-name">{{ t.name }}<span class="faint2">n = {{ t.n.toLocaleString() }}</span></div>
              <div class="dist-bar" role="group" :aria-label="t.name + ' 分布'">
                <button v-for="s in t.segs" :key="s.cls" class="dist-seg"
                  :class="{ on: distSel && distSel.task === t.name && distSel.cls === s.cls }"
                  :style="{ width: s.pct + '%' }"
                  @click="pickSeg(t.name, s)">
                  <span v-if="s.pct > 12">{{ s.cls }} {{ s.pct.toFixed(1) }}%</span>
                </button>
              </div>
            </div>
          </div>
          <transition name="fadeup">
            <div v-if="distSel" class="dist-read">
              <b>{{ distSel.task }} · {{ distSel.cls }}</b> 占 {{ distSel.pct.toFixed(1) }}%,约
              <b>{{ distSel.count.toLocaleString() }}</b> 名受访者。
              <span v-if="distSel.cls === '中'">注意:素养“中间档”最小——它在后面的混淆矩阵与各类别 F1 中都最难判定。</span>
            </div>
          </transition>
        </LabPanel>

        <!-- ───────── LAB 04 跨年趋势 ───────── -->
        <LabPanel no="LAB · 04" title="2009–2024:素养下行与脆弱回升"
          lede="把鼠标移到任意年份(或直接点按),读取该年的 Big-5 均分与财务脆弱率。脆弱率自 2012 起计算——2009 缺两道组件题,我们不为它编数。"
          fig="F13_trend.png" @fig="openFig('F13_trend.png', '图13 · 2009–2024 跨年趋势')">
          <div class="trend-ctl">
            <button class="chip-btn" :class="{ on: showBig }" @click="showBig = !showBig">● Big-5 均分</button>
            <button class="chip-btn frag" :class="{ on: showFrag }" @click="showFrag = !showFrag">● 财务脆弱率</button>
          </div>
          <div class="viz">
            <svg :viewBox="`0 0 ${TW} ${TH}`" role="img" aria-label="跨年份趋势折线图">
              <g stroke="rgba(255,255,255,.08)">
                <line v-for="g in 4" :key="g" :x1="TP.l" :x2="TW - TP.r"
                  :y1="TP.t + (g - 1) * (TH - TP.t - TP.b) / 3" :y2="TP.t + (g - 1) * (TH - TP.t - TP.b) / 3" />
              </g>
              <!-- 轴刻度 -->
              <g font-size="12" fill="#7e93a8">
                <text :x="TP.l - 8" :y="yBig(3.3) + 4" text-anchor="end" fill="#7fc79e">3.3</text>
                <text :x="TP.l - 8" :y="yBig(2.9) + 4" text-anchor="end" fill="#7fc79e">2.9</text>
                <text :x="TP.l - 8" :y="yBig(2.5) + 4" text-anchor="end" fill="#7fc79e">2.5</text>
                <text :x="TW - TP.r + 8" :y="yFrag(42) + 4" fill="#f0907a">42%</text>
                <text :x="TW - TP.r + 8" :y="yFrag(35) + 4" fill="#f0907a">35%</text>
                <text :x="TW - TP.r + 8" :y="yFrag(28) + 4" fill="#f0907a">28%</text>
              </g>
              <!-- 折线 -->
              <polyline v-if="showBig" :points="bigPts" fill="none" stroke="#6fd3a7" stroke-width="3" stroke-linejoin="round" />
              <polyline v-if="showFrag" :points="fragPts" fill="none" stroke="#f0907a" stroke-width="3"
                stroke-dasharray="7 6" stroke-linejoin="round" />
              <!-- 选中竖线 -->
              <line :x1="tX(trendIdx)" :x2="tX(trendIdx)" :y1="TP.t" :y2="TH - TP.b" stroke="rgba(233,208,137,.5)" stroke-dasharray="3 4" />
              <!-- 数据点 + 命中区 -->
              <g v-for="(y, i) in trend.years" :key="y">
                <circle v-if="showBig" :cx="tX(i)" :cy="yBig(trend.big5Mean[i])" :r="trendIdx === i ? 7 : 4.5" fill="#6fd3a7" />
                <circle v-if="showFrag && trend.fragilityPct[i] != null" :cx="tX(i)" :cy="yFrag(trend.fragilityPct[i])"
                  :r="trendIdx === i ? 7 : 4.5" fill="#f0907a" />
                <text :x="tX(i)" :y="TH - 8" text-anchor="middle" font-size="13"
                  :fill="trendIdx === i ? '#e9d089' : '#8da2b5'">{{ y }}</text>
                <rect :x="tX(i) - 46" y="0" width="92" :height="TH" fill="transparent" style="cursor:pointer"
                  @mouseenter="trendIdx = i" @click="trendIdx = i" />
              </g>
            </svg>
          </div>
          <div class="readouts">
            <div class="ro"><div class="k">年份</div><div class="v gold">{{ trend.years[trendIdx] }}</div></div>
            <div class="ro"><div class="k">Big-5 平均答对</div><div class="v green">{{ trend.big5Mean[trendIdx].toFixed(2) }} 题</div></div>
            <div class="ro"><div class="k">财务脆弱率</div>
              <div class="v red">{{ trend.fragilityPct[trendIdx] == null ? '—' : trend.fragilityPct[trendIdx].toFixed(1) + '%' }}</div></div>
          </div>
          <p class="lab-note">{{ trend.note }} 脆弱率在 2024 的回升,与近年“家庭财务重新承压”的宏观观察一致。(逐年取值由论文图 13 读取)</p>
        </LabPanel>

        <!-- ───────── LAB 05 相关性 ───────── -->
        <LabPanel no="LAB · 05" title="建模前的变量先验:谁和谁同向?"
          lede="Spearman 相关给出第一层证据:财务满意度、收入、教育与素养 / 韧性清晰正相关,信用卡数量与韧性弱负相关。点按任意一行看解读。"
          fig="F5_correlation.png" @fig="openFig('F5_correlation.png', '图5 · 关键变量相关性')">
          <div class="corr-rows" role="list">
            <button v-for="(c, i) in corrPairs" :key="i" class="corr-row" :class="{ on: corrSel === i }"
              role="listitem" @click="corrSel = i" @mouseenter="corrSel = i">
              <span class="corr-pair">{{ c.a }} <i>×</i> {{ c.b }}</span>
              <span class="corr-track">
                <span class="corr-zero"></span>
                <span class="corr-fill" :class="{ neg: c.r < 0 }"
                  :style="c.r >= 0
                    ? { left: '50%', width: (c.r * 50) + '%' }
                    : { right: '50%', width: (-c.r * 50) + '%' }"></span>
              </span>
              <b class="corr-v" :class="{ neg: c.r < 0 }">{{ c.r > 0 ? '+' : '' }}{{ c.r.toFixed(2) }}</b>
            </button>
          </div>
          <transition name="fadeup">
            <p class="dist-read" :key="corrSel">{{ corrPairs[corrSel].note }}</p>
          </transition>
          <p class="lab-note">这些只是“先验”——它们指出值得纳入的特征方向,而最终谁更重要,要由方法页的置换重要性在监督学习里回答(两者相互印证)。</p>
        </LabPanel>

        <!-- ───────── LAB 06 九宫格 ───────── -->
        <LabPanel no="LAB · 06" title="素养 × 风险:九宫格的真实疆域"
          lede="两轴交叉得到九种人格,格子按真实占比着色。点开任意格子看人数,或前往图鉴读完整画像。"
          fig="F14_persona_grid.png" @fig="openFig('F14_persona_grid.png', '图14 · 九宫格人格分布')">
          <div class="lab-split">
            <div class="grid-wrap">
              <div class="grid-axis-y"><span>高</span><span>中</span><span>低</span><i>素养 ↑</i></div>
              <div>
                <div class="grid9d" role="group" aria-label="九宫格人格分布">
                  <button v-for="c in gridCells" :key="c.name_cn" class="g-cell"
                    :class="{ on: gridSel && gridSel.name_cn === c.name_cn }"
                    :style="{ '--pc': c.color, '--alpha': Math.min(0.62, 0.16 + c.pct / 30) }"
                    @click="gridSel = c">
                    <b>{{ c.name_cn }}</b><span>{{ c.pct.toFixed(1) }}%</span>
                  </button>
                </div>
                <div class="grid-axis-x"><span>保守</span><span>平衡</span><span>进取</span><i>风险 →</i></div>
              </div>
            </div>
            <div>
              <transition name="fadeup" mode="out-in">
                <div v-if="gridSel" :key="gridSel.name_cn" class="g-detail" :style="{ '--pc': gridSel.color }">
                  <p class="g-d-name">{{ gridSel.emoji }} {{ gridSel.name_cn }} <i>{{ gridSel.name_en }}</i></p>
                  <p class="g-d-meta">素养 {{ gridSel.lit }} × 风险 {{ gridSel.risk }} · 占 {{ gridSel.pct.toFixed(2) }}%
                    ≈ {{ Math.round(gridSel.pct / 100 * sampleN).toLocaleString() }} 人</p>
                  <p class="g-d-tag">{{ gridSel.tagline }}</p>
                  <button class="chip-btn" @click="router.push('/gallery')">在图鉴中查看 →</button>
                </div>
                <div v-else class="g-detail muted-detail">
                  <p class="ctl-h">真实占比 Top 3</p>
                  <div class="top-rows">
                    <div class="top-row" v-for="t in gridTop" :key="t.name_cn">
                      <span>{{ t.emoji }} {{ t.name_cn }}</span>
                      <span class="top-track"><span class="top-fill" :style="{ width: (t.pct / 22) * 100 + '%', background: t.color }"></span></span>
                      <b>{{ t.pct.toFixed(1) }}%</b>
                    </div>
                  </div>
                  <p class="lab-note">“摸索学习者 + 保本新手”两类低素养人群合计近 30%,是金融教育的主战场;素养低却偏好高风险的“莽撞探险家”(8.5%)是干预重点;最少的是“成长冲锋者”(3.4%)。</p>
                </div>
              </transition>
            </div>
          </div>
        </LabPanel>
      </div>

      <div v-else class="state"><div class="spinner"></div></div>

      <!-- 论文图集 -->
      <section class="archive rise">
        <h2 class="a-h2">论文图集 <span class="faint">· 点击放大</span></h2>
        <div class="a-grid">
          <button v-for="a in archive" :key="a.f" class="a-card" @click="openFig(a.f, a.t)">
            <img :src="fig(a.f)" :alt="a.t" loading="lazy" />
            <span>{{ a.t }}</span>
          </button>
        </div>
      </section>

      <div class="d-foot card rise">
        <p class="muted">数据看完了——这些标签是被哪些模型学会的?调参、诊断与解释全过程在方法页,那里还有一座能实时运行模型的 What-if 实验台。</p>
        <div class="d-foot-cta">
          <button class="btn btn-ghost" @click="router.push('/method')">方法与模型 →</button>
          <button class="btn btn-primary" @click="router.push({ path: '/method', query: { lab: 'whatif' } })">直达 What-if 实验台 →</button>
        </div>
        <p class="faint src">数据来源:<a :href="dataSource.url" target="_blank" rel="noopener" class="ulink">{{ dataSource.name }}</a></p>
      </div>
    </div>

    <Lightbox :src="lbSrc" :caption="lbCap" @close="lbSrc = ''" />
  </main>
</template>

<style scoped>
.data{padding:50px 0 20px}
.d-head{max-width:66ch;margin-bottom:28px}
.d-head h1{font-size:clamp(1.9rem,4.5vw,2.7rem);margin:6px 0 12px}

.facts{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:34px;
  padding:24px 22px;background:var(--grad-navy);border-radius:var(--r-lg);box-shadow:var(--shadow-lg)}
.fact{text-align:center}
.fact-n{font-family:var(--serif);font-weight:700;font-size:1.8rem;background:var(--grad-gold);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.fact-l{color:#b9c2cf!important;font-size:.86rem;margin-top:2px}

.labs{display:flex;flex-direction:column;gap:26px}

/* LAB 01 */
.base-rows{display:flex;flex-direction:column;gap:12px}
.base-row{display:grid;grid-template-columns:92px 1fr auto;align-items:center;gap:12px;font-size:.92rem}
.base-row .nm{color:var(--on-dark-soft)}
.base-row b{font-family:var(--serif);color:#fff;font-variant-numeric:tabular-nums}
.base-track{height:12px;border-radius:999px;background:rgba(255,255,255,.1);overflow:hidden}
.base-fill{height:100%;border-radius:999px;background:var(--grad-gold)}
.base-fill.alt{background:linear-gradient(90deg,#6fd3a7,#2e8f6a)}
.feat-chip{padding:.4em .9em;border-radius:10px;font-size:.88rem;color:var(--on-dark-soft);
  background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14)}
.feat-chip b{color:var(--gold-1);margin-left:.35em}

/* LAB 02 */
.label-pane{margin-top:20px}
.b5-rows,.res-rows{display:flex;flex-direction:column;gap:13px}
.b5-row{display:flex;justify-content:space-between;gap:14px;align-items:center;flex-wrap:wrap;
  padding:11px 13px;border-radius:12px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.09)}
.b5-meta{display:flex;flex-direction:column;gap:2px;min-width:0}
.b5-meta b{color:#fff;font-size:.95rem}
.b5-hint{color:var(--on-dark-faint);font-size:.8rem}
.b5-stat{color:var(--gold-1);font-size:.76rem}
.b5-btns{display:flex;gap:6px;flex:none}
.res-row{padding:11px 13px;border-radius:12px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.09)}
.res-meta{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:8px}
.res-meta b{color:#fff}
.res-meta .w{font-size:.76rem;color:#241a08;background:var(--grad-gold);padding:.1em .55em;border-radius:999px;font-weight:700}

.band-rail{display:flex;gap:8px}
.band{flex:1;text-align:center;padding:12px 6px;border-radius:12px;background:rgba(255,255,255,.05);
  border:1px solid rgba(255,255,255,.1);transition:all .25s var(--ease)}
.band b{display:block;color:var(--on-dark-soft);font-size:1.05rem}
.band span{font-size:.78rem;color:var(--on-dark-faint)}
.band.on{background:var(--grad-gold);border-color:transparent;box-shadow:0 8px 22px rgba(199,154,58,.35)}
.band.on b,.band.on span{color:#241a08}

.gauge{position:relative;height:18px;border-radius:999px;background:rgba(255,255,255,.1);overflow:visible;margin:26px 0 8px}
.gauge-fill{height:100%;border-radius:999px;background:linear-gradient(90deg,#e07856,#e9c46a 48%,#6fd3a7);transition:width .45s var(--ease)}
.gauge-mark{position:absolute;top:-5px;bottom:-5px;width:2px;background:#fff;opacity:.75}
.gauge-num{position:absolute;top:-26px;transform:translateX(-50%);font-family:var(--serif);font-weight:700;color:var(--gold-1)}

/* LAB 03 */
.dist-rows{display:flex;flex-direction:column;gap:16px}
.dist-name{font-size:.95rem;color:var(--on-dark-soft);margin-bottom:6px}
.dist-name .faint2{color:var(--on-dark-faint);font-size:.8rem;margin-left:.7em}
.dist-bar{display:flex;height:42px;border-radius:12px;overflow:hidden;border:1px solid rgba(255,255,255,.12)}
.dist-seg{position:relative;display:grid;place-items:center;font-size:.84rem;font-weight:600;color:#0e1925;
  background:linear-gradient(180deg,#ead089,#c79a3a);transition:filter .2s,transform .2s}
.dist-seg:nth-child(2){background:linear-gradient(180deg,#9fc4e8,#5c87b4);color:#0c1622}
.dist-seg:nth-child(3){background:linear-gradient(180deg,#86dcb4,#3f9c74)}
.dist-seg:hover{filter:brightness(1.1)}
.dist-seg.on{outline:2px solid #fff;outline-offset:-2px;z-index:1}
.dist-read{margin-top:14px;padding:13px 16px;border-radius:12px;font-size:.92rem;line-height:1.7;
  background:rgba(233,208,137,.1);border:1px solid rgba(233,208,137,.3);color:var(--on-dark)}
.dist-read b{color:var(--gold-1)}

/* LAB 04 */
.trend-ctl{display:flex;gap:8px;margin-bottom:12px}
.trend-ctl .chip-btn.on{background:rgba(111,211,167,.18);color:#6fd3a7;border-color:rgba(111,211,167,.4);box-shadow:none}
.trend-ctl .chip-btn.frag.on{background:rgba(240,144,122,.16);color:#f0907a;border-color:rgba(240,144,122,.4)}

/* LAB 05 */
.corr-rows{display:flex;flex-direction:column;gap:8px}
.corr-row{display:grid;grid-template-columns:minmax(150px,.8fr) 1.4fr 64px;align-items:center;gap:14px;
  padding:10px 13px;border-radius:12px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.09);
  text-align:left;transition:all .2s var(--ease)}
.corr-row:hover,.corr-row.on{border-color:rgba(233,208,137,.45);background:rgba(255,255,255,.07)}
.corr-pair{font-size:.92rem;color:var(--on-dark)}
.corr-pair i{color:var(--on-dark-faint);font-style:normal;margin:0 .25em}
.corr-track{position:relative;height:10px;border-radius:999px;background:rgba(255,255,255,.1);overflow:hidden}
.corr-zero{position:absolute;left:50%;top:-2px;bottom:-2px;width:1.5px;background:rgba(255,255,255,.4)}
.corr-fill{position:absolute;top:0;bottom:0;border-radius:999px;background:linear-gradient(90deg,#9fd9b8,#3f9c74)}
.corr-fill.neg{background:linear-gradient(90deg,#e07856,#f0a48d)}
.corr-v{font-family:var(--serif);color:#6fd3a7;text-align:right;font-variant-numeric:tabular-nums}
.corr-v.neg{color:#f0907a}

/* LAB 06 */
.grid-wrap{display:grid;grid-template-columns:auto 1fr;gap:10px;align-items:stretch}
.grid-axis-y{display:grid;grid-template-rows:repeat(3,1fr);align-items:center;justify-items:end;
  font-size:.82rem;color:var(--on-dark-faint);position:relative;padding-right:4px;padding-bottom:26px}
.grid-axis-y i{position:absolute;left:-10px;top:50%;transform:translate(-50%,-50%) rotate(-90deg);
  font-style:normal;font-size:.74rem;letter-spacing:.1em;color:var(--gold-1);white-space:nowrap}
.grid-axis-x{display:grid;grid-template-columns:repeat(3,1fr);justify-items:center;margin-top:8px;
  font-size:.82rem;color:var(--on-dark-faint);position:relative}
.grid-axis-x i{position:absolute;right:-6px;top:22px;font-style:normal;font-size:.74rem;letter-spacing:.1em;color:var(--gold-1)}
.grid9d{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.g-cell{padding:16px 8px;border-radius:14px;text-align:center;transition:all .22s var(--ease);
  background:color-mix(in srgb,var(--pc) calc(var(--alpha) * 100%),rgba(255,255,255,.04));
  border:1px solid color-mix(in srgb,var(--pc) 45%,rgba(255,255,255,.12))}
.g-cell b{display:block;color:#fff;font-size:.92rem}
.g-cell span{font-size:.8rem;color:rgba(255,255,255,.75);font-variant-numeric:tabular-nums}
.g-cell:hover{transform:translateY(-3px);box-shadow:0 12px 28px rgba(0,0,0,.35)}
.g-cell.on{outline:2px solid var(--gold-1);outline-offset:1px}
.g-detail{padding:18px 20px;border-radius:14px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.12);min-height:200px}
.g-d-name{font-family:var(--serif);font-size:1.3rem;color:#fff}
.g-d-name i{font-style:italic;font-size:.78em;color:var(--on-dark-faint);margin-left:.4em}
.g-d-meta{font-size:.84rem;color:var(--gold-1);margin:6px 0 10px}
.g-d-tag{font-size:.95rem;color:var(--on-dark-soft);line-height:1.7;margin-bottom:14px}
.top-rows{display:flex;flex-direction:column;gap:10px}
.top-row{display:grid;grid-template-columns:minmax(120px,auto) 1fr 56px;align-items:center;gap:10px;font-size:.9rem;color:var(--on-dark-soft)}
.top-track{height:10px;border-radius:999px;background:rgba(255,255,255,.1);overflow:hidden}
.top-fill{display:block;height:100%;border-radius:999px}
.top-row b{text-align:right;color:#fff;font-variant-numeric:tabular-nums}

/* 图集 */
.archive{margin-top:40px}
.a-h2{font-size:1.5rem;margin-bottom:16px}
.a-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.a-card{display:flex;flex-direction:column;gap:8px;padding:10px;border-radius:var(--r);background:var(--card);
  border:1px solid var(--line);box-shadow:var(--shadow-sm);transition:all .25s var(--ease);text-align:left}
.a-card img{width:100%;height:150px;object-fit:contain;border-radius:8px;background:#fff}
.a-card span{font-size:.84rem;color:var(--ink-soft);padding:0 4px 4px}
.a-card:hover{transform:translateY(-4px);box-shadow:var(--shadow);border-color:var(--gold)}

.d-foot{margin-top:34px;padding:30px 32px;text-align:center}
.d-foot-cta{display:flex;gap:12px;justify-content:center;margin:16px 0 14px;flex-wrap:wrap}
.src{font-size:.86rem}
.ulink{text-decoration:underline;text-underline-offset:3px;color:var(--gold)}

.state{display:grid;place-items:center;padding:80px 0}
.spinner{width:40px;height:40px;border:4px solid var(--paper-2);border-top-color:var(--gold);border-radius:50%;animation:spin 1s linear infinite}

.fadeup-enter-active{transition:all .3s var(--ease)}
.fadeup-enter-from{opacity:0;transform:translateY(8px)}
.fadeup-leave-active{transition:all .18s var(--ease)}
.fadeup-leave-to{opacity:0}

@media (max-width:820px){
  .facts{grid-template-columns:repeat(2,1fr)}
  .a-grid{grid-template-columns:1fr 1fr}
  .b5-row{flex-direction:column;align-items:flex-start}
  .corr-row{grid-template-columns:1fr;gap:8px}
  .corr-v{text-align:left}
}
@media (max-width:540px){.a-grid{grid-template-columns:1fr}}
</style>
