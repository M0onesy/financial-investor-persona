<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue'
import { store, loadMeta, loadModel } from '../../store.js'
import { predictAll, predictTask } from '../../rf.js'
import { whatIfFields, whatIfPresets, paperWhatIf } from '../../data/research.js'
import LabPanel from './LabPanel.vue'

/* ── 阶段:未启动 → 加载中 → 就绪 ── */
const started = ref(false)
const loading = ref(false)
const err = ref('')

async function start() {
  if (started.value || loading.value) return
  loading.value = true; err.value = ''
  try {
    await loadMeta()
    await loadModel()
    started.value = true
    applyPreset(whatIfPresets[1]) // 默认载入“年轻起步”:动态范围大,贡献与扫描一眼可读
  } catch (e) {
    err.value = e?.message || '模型加载失败,请确认 model.json 与站点同源部署。'
  } finally { loading.value = false }
}

/* ── 字段定义(题面 / 选项来自 model-meta)── */
const SHORT = {
  J1: '财务满意度', A8: '家庭收入档', J32: '信用记录自评', J3: '收支结构',
  B14: '持有非退休投资', C4: '个人退休账户 IRA', C1: '雇主退休计划', B2: '储蓄账户',
  A3a: '年龄段', A5: '最高学历', M1_1: '日常理财信心', M4: '金融知识自评', A50a: '性别',
}
const SLIDER_FIELDS = ['J1', 'M1_1', 'M4']
const SELECT_FIELDS = ['A8', 'A5']
const fieldDefs = computed(() => {
  const fs = store.meta?.features || []
  return whatIfFields.map(f => fs.find(x => x.field === f)).filter(Boolean)
})
function kind(f) {
  if (SLIDER_FIELDS.includes(f.field)) return 'slider'
  if (SELECT_FIELDS.includes(f.field)) return 'select'
  return 'chips'
}

/* ── 本地作答(独立于正式测试)── */
const answers = ref({})
const answered = (f) => answers.value[f] !== undefined && answers.value[f] !== null && answers.value[f] !== ''
const answeredCount = computed(() => whatIfFields.filter(answered).length)
function setAns(f, v) { answers.value = { ...answers.value, [f]: v } }
function clearAns(f) { const a = { ...answers.value }; delete a[f]; answers.value = a }
function applyPreset(p) { answers.value = { ...p.answers } }
const activePreset = computed(() => {
  const a = answers.value
  const same = (p) => {
    const keys = new Set([...Object.keys(a), ...Object.keys(p.answers)])
    for (const k of keys) if (String(a[k]) !== String(p.answers[k])) return false
    return true
  }
  return (whatIfPresets.find(same) || {}).key || ''
})
const sliderStyle = (v, min, max) => ({ '--p': ((v - min) / (max - min)) * 100 + '%' })

/* ── 实时推理(防抖)── */
const result = ref(null)
const deltas = ref([])
const focusField = ref('J1')
const sweep = ref({ field: '', pts: [] })
const sweepHover = ref(-1)
const computing = ref(false)
let timer = null

const pFit = (t) => { const i = t.classes.indexOf('韧性充足'); return i >= 0 ? t.probs[i] : 0 }

function recompute() {
  const model = store.model
  if (!model) return
  computing.value = true
  try {
    const res = predictAll(model, answers.value)
    result.value = res
    const base = pFit(res.res)
    // 各特征贡献:与“平均用户”取值(=模型自身的中位数/众数填补)对比
    const ds = []
    for (const f of whatIfFields) {
      if (!answered(f)) continue
      const a = { ...answers.value }; delete a[f]
      const without = predictTask(model, 'resilience', a)
      ds.push({ field: f, name: SHORT[f] || f, delta: base - pFit(without) })
    }
    ds.sort((x, y) => Math.abs(y.delta) - Math.abs(x.delta))
    deltas.value = ds
    // 单变量扫描:真实的局部 PDP 切片
    const def = fieldDefs.value.find(x => x.field === focusField.value)
    if (def) {
      const pts = def.opts.map(o => {
        const a = { ...answers.value, [def.field]: o.value }
        return { label: o.label, value: o.value, p: pFit(predictTask(model, 'resilience', a)) }
      })
      sweep.value = { field: def.field, q: def.q, pts }
    }
  } catch (e) { err.value = e?.message || '推理出错' }
  computing.value = false
}
function schedule() {
  if (!started.value) return
  clearTimeout(timer)
  timer = setTimeout(recompute, 160)
}
watch([answers, focusField], schedule, { deep: true })
onBeforeUnmount(() => clearTimeout(timer))

/* ── 展示辅助 ── */
function rows(t) {
  if (!t) return []
  return t.classes.map((c, i) => ({ name: c, pct: Math.round(t.probs[i] * 100), top: c === t.label }))
    .sort((a, b) => b.pct - a.pct)
}
const litRows = computed(() => rows(result.value?.lit))
const riskRows = computed(() => rows(result.value?.risk))
const score = computed(() => result.value?.resilienceScore ?? 0)
const RING = 2 * Math.PI * 52

/* sweep 图几何 */
const SW = 560; const SH = 170; const SP = { l: 40, r: 14, t: 14, b: 30 }
const sx = (i, n) => SP.l + (n <= 1 ? 0 : (i * (SW - SP.l - SP.r)) / (n - 1))
const sDomain = computed(() => {
  const ps = sweep.value.pts.map(p => p.p)
  if (!ps.length) return [0, 1]
  let lo = Math.min(...ps); let hi = Math.max(...ps)
  const pad = Math.max(0.02, (hi - lo) * 0.25)
  lo = Math.max(0, lo - pad); hi = Math.min(1, hi + pad)
  return [lo, hi]
})
const sy = (p) => {
  const [lo, hi] = sDomain.value
  return SP.t + (1 - (p - lo) / (hi - lo || 1)) * (SH - SP.t - SP.b)
}
const sweepLine = computed(() => sweep.value.pts.map((p, i) => `${sx(i, sweep.value.pts.length)},${sy(p.p)}`).join(' '))
const tick = (label, value) => (String(label).length <= 4 ? label : String(value))
</script>

<template>
  <LabPanel no="LAB · 08" title="What-if 实验台:让真实模型当场回答"
    lede="这不是示意图——下方运行的就是网站推理用的同一个 LightGBM(5 折 × isotonic 校准)。改动任意条件,三个画像与韧性分即时重算;留空的题目由模型用训练样本的中位数 / 众数填补,等价于论文中的“平均用户”。">

    <!-- 启动门 -->
    <div v-if="!started" class="wf-gate">
      <p class="wf-gate-t">完整模型(model.json,约 16 MB)按需加载,推理全程在你的浏览器里完成,不上传任何数据。</p>
      <button class="btn btn-primary" :disabled="loading" @click="start">
        {{ loading ? '正在加载模型…' : '▶ 启动实验台(加载完整模型)' }}
      </button>
      <div v-if="loading" class="spinner wf-sp" aria-label="加载中"></div>
      <p v-if="err" class="wf-err">⚠ {{ err }}</p>
      <p class="lab-note">论文 §7.7 的局部 what-if 正是这样做的:对某个样本逐项改为“平均用户”取值,观察韧性概率的变化。这里把同样的分析交到你手上。</p>
    </div>

    <!-- 实验台 -->
    <div v-else class="wf">
      <div class="wf-presets">
        <span class="ctl-h" style="margin:0">起点画像</span>
        <button v-for="p in whatIfPresets" :key="p.key" class="chip-btn"
          :class="{ on: activePreset === p.key }" :title="p.desc" @click="applyPreset(p)">{{ p.name }}</button>
        <span class="wf-count">已设定 {{ answeredCount }} / {{ whatIfFields.length }} 项,其余按“平均用户”填补</span>
      </div>

      <div class="lab-split wf-split">
        <!-- 控件列 -->
        <div class="wf-ctls">
          <div v-for="f in fieldDefs" :key="f.field" class="wf-ctl" :class="{ set: answered(f.field) }">
            <div class="wf-ctl-top">
              <button class="wf-ctl-name" :title="f.q" @click="focusField = f.field">
                {{ SHORT[f.field] || f.field }}
                <span v-if="focusField === f.field" class="wf-focus">扫描中</span>
              </button>
              <button v-if="answered(f.field)" class="wf-clear" @click="clearAns(f.field)">设为平均 ✕</button>
            </div>

            <!-- 滑杆 -->
            <div v-if="kind(f) === 'slider'" class="slider">
              <div class="s-top"><span class="nm">{{ f.q }}</span>
                <span class="val">{{ answered(f.field) ? answers[f.field] : '平均' }}</span></div>
              <input class="rg" type="range" :min="f.opts[0].value" :max="f.opts[f.opts.length - 1].value" step="1"
                :value="answered(f.field) ? answers[f.field] : Math.round((f.opts[0].value + f.opts[f.opts.length - 1].value) / 2)"
                :style="sliderStyle(answered(f.field) ? answers[f.field] : (f.opts[0].value + f.opts[f.opts.length - 1].value) / 2, f.opts[0].value, f.opts[f.opts.length - 1].value)"
                :aria-label="f.q"
                @input="setAns(f.field, Number($event.target.value))" />
            </div>

            <!-- 下拉 -->
            <select v-else-if="kind(f) === 'select'" class="wf-select" :aria-label="f.q"
              :value="answered(f.field) ? String(answers[f.field]) : ''"
              @change="$event.target.value === '' ? clearAns(f.field) : setAns(f.field, Number($event.target.value))">
              <option value="">(平均用户)</option>
              <option v-for="o in f.opts" :key="o.value" :value="String(o.value)">{{ o.label }}</option>
            </select>

            <!-- 选项钮 -->
            <div v-else class="chips">
              <button v-for="o in f.opts" :key="o.value" class="chip-btn"
                :class="{ on: answered(f.field) && String(answers[f.field]) === String(o.value) }"
                @click="String(answers[f.field]) === String(o.value) ? clearAns(f.field) : setAns(f.field, o.value)">
                {{ o.label }}</button>
            </div>
          </div>
        </div>

        <!-- 输出列 -->
        <div class="wf-out" v-if="result">
          <div class="wf-headline" :style="{ '--pc': result.persona.color }">
            <div class="wf-ring-wrap">
              <svg viewBox="0 0 120 120" class="wf-ring" role="img" :aria-label="'韧性分 ' + score">
                <circle cx="60" cy="60" r="52" fill="none" stroke="rgba(255,255,255,.12)" stroke-width="10" />
                <circle cx="60" cy="60" r="52" fill="none" stroke="url(#wfg)" stroke-width="10" stroke-linecap="round"
                  :stroke-dasharray="RING" :stroke-dashoffset="RING * (1 - score / 100)"
                  transform="rotate(-90 60 60)" style="transition:stroke-dashoffset .5s var(--ease)" />
                <defs><linearGradient id="wfg" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0" stop-color="#e9d089" /><stop offset="1" stop-color="#6fd3a7" />
                </linearGradient></defs>
              </svg>
              <div class="wf-ring-c"><b>{{ score }}</b><span>韧性分</span></div>
            </div>
            <div class="wf-persona">
              <p class="wf-p-cap">当前画像</p>
              <p class="wf-p-name">{{ result.persona.emoji }} {{ result.persona.name_cn }}</p>
              <p class="wf-p-meta">素养 {{ result.lit.label }} × 风险 {{ result.risk.label }} ·
                韧性「{{ result.res.label }}」<span v-if="computing" class="wf-busy">重算中…</span></p>
            </div>
          </div>

          <div class="wf-bars">
            <div class="wf-bargroup">
              <p class="ctl-h">金融素养</p>
              <div v-for="b in litRows" :key="b.name" class="wf-bar">
                <span class="nm" :class="{ top: b.top }">{{ b.name }}</span>
                <span class="tr"><span class="fl" :class="{ top: b.top }" :style="{ width: b.pct + '%' }"></span></span>
                <b>{{ b.pct }}%</b>
              </div>
            </div>
            <div class="wf-bargroup">
              <p class="ctl-h">风险偏好</p>
              <div v-for="b in riskRows" :key="b.name" class="wf-bar">
                <span class="nm" :class="{ top: b.top }">{{ b.name }}</span>
                <span class="tr"><span class="fl" :class="{ top: b.top }" :style="{ width: b.pct + '%' }"></span></span>
                <b>{{ b.pct }}%</b>
              </div>
            </div>
          </div>

          <!-- 各项贡献 -->
          <p class="ctl-h">各项设定对「韧性充足」概率的贡献(相对平均用户)</p>
          <div class="wf-deltas" v-if="deltas.length">
            <span v-for="d in deltas" :key="d.field" class="wf-delta" :class="{ neg: d.delta < 0 }">
              {{ d.name }} <b>{{ d.delta >= 0 ? '+' : '−' }}{{ Math.abs(d.delta).toFixed(3) }}</b>
            </span>
          </div>
          <p v-else class="lab-note" style="margin-top:4px">尚未设定任何条件——先点上方任意画像,或直接调整左侧条件。</p>

          <!-- 单变量扫描 -->
          <p class="ctl-h">单变量扫描:沿「{{ SHORT[sweep.field] || sweep.field }}」滑过所有取值</p>
          <div class="viz" v-if="sweep.pts.length">
            <svg :viewBox="`0 0 ${SW} ${SH}`" role="img" aria-label="韧性概率随所选变量变化曲线">
              <g stroke="rgba(255,255,255,.08)">
                <line v-for="g in 3" :key="g" :x1="SP.l" :x2="SW - SP.r"
                  :y1="SP.t + (g - 1) * (SH - SP.t - SP.b) / 2" :y2="SP.t + (g - 1) * (SH - SP.t - SP.b) / 2" />
              </g>
              <g font-size="11" fill="#7e93a8">
                <text :x="SP.l - 6" :y="sy(sDomain[1]) + 4" text-anchor="end">{{ (sDomain[1] * 100).toFixed(0) }}%</text>
                <text :x="SP.l - 6" :y="sy(sDomain[0]) + 4" text-anchor="end">{{ (sDomain[0] * 100).toFixed(0) }}%</text>
              </g>
              <polyline :points="sweepLine" fill="none" stroke="#e9d089" stroke-width="2.5" stroke-linejoin="round" />
              <g v-for="(p, i) in sweep.pts" :key="i">
                <circle :cx="sx(i, sweep.pts.length)" :cy="sy(p.p)" :r="sweepHover === i ? 6 : 3.5"
                  :fill="String(answers[sweep.field]) === String(p.value) ? '#6fd3a7' : '#e9d089'" />
                <text :x="sx(i, sweep.pts.length)" :y="SH - 10" text-anchor="middle" font-size="10" fill="#8da2b5">
                  {{ tick(p.label, p.value) }}</text>
                <rect :x="sx(i, sweep.pts.length) - 18" y="0" width="36" :height="SH" fill="transparent"
                  style="cursor:pointer" @mouseenter="sweepHover = i" @click="setAns(sweep.field, p.value)" />
              </g>
            </svg>
            <p class="viz-cap">
              <template v-if="sweepHover >= 0 && sweep.pts[sweepHover]">
                {{ sweep.pts[sweepHover].label }} → P(韧性充足) = {{ (sweep.pts[sweepHover].p * 100).toFixed(1) }}%(点击可直接设为该值)
              </template>
              <template v-else>这是一条在你的画像附近、由模型实时算出的局部依赖曲线;绿色点为当前取值。点左侧任意条件名可切换扫描对象。</template>
            </p>
          </div>

          <!-- 论文参照 -->
          <p class="ctl-h">论文同款分析(基线概率 0.936 的高韧性样本)</p>
          <div class="wf-deltas paper">
            <span v-for="d in paperWhatIf.deltas" :key="d.field" class="wf-delta" :class="{ neg: d.delta < 0 }">
              {{ d.name }} <b>{{ d.delta >= 0 ? '+' : '−' }}{{ Math.abs(d.delta).toFixed(3) }}</b>
            </span>
          </div>
          <p class="lab-note">读法一致:正值表示该项设定把韧性概率从“平均用户”水平往上拉,负值则相反——它能直接回答“改善哪一项最能提升韧性”。(来源 paper/tables/local_whatif_resilience.csv)</p>
        </div>
      </div>
    </div>
  </LabPanel>
</template>

<style scoped>
.wf-gate{display:flex;flex-direction:column;align-items:flex-start;gap:14px;padding:6px 0 2px}
.wf-gate-t{color:var(--on-dark-soft);max-width:62ch;line-height:1.75}
.wf-sp{width:30px;height:30px;border:3px solid rgba(255,255,255,.15);border-top-color:var(--gold-1);
  border-radius:50%;animation:spin 1s linear infinite}
.wf-err{color:#f0907a;font-weight:600}

.wf-presets{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:18px}
.wf-count{font-size:.8rem;color:var(--on-dark-faint);margin-left:auto}

.wf-split{grid-template-columns:minmax(280px,1fr) 1.35fr}
.wf-ctls{display:flex;flex-direction:column;gap:10px;max-height:760px;overflow:auto;padding-right:6px;
  scrollbar-width:thin;scrollbar-color:rgba(233,208,137,.4) transparent}
.wf-ctl{padding:11px 13px;border-radius:12px;background:rgba(255,255,255,.045);
  border:1px solid rgba(255,255,255,.09);transition:border-color .2s}
.wf-ctl.set{border-color:rgba(233,208,137,.45)}
.wf-ctl-top{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:7px}
.wf-ctl-name{font-weight:700;color:#fff;font-size:.93rem;text-align:left;display:inline-flex;align-items:center;gap:.5em}
.wf-ctl-name:hover{color:var(--gold-1)}
.wf-focus{font-size:.68rem;font-weight:700;color:#0e1925;background:var(--grad-gold);
  padding:.12em .55em;border-radius:999px}
.wf-clear{font-size:.74rem;color:var(--on-dark-faint);text-decoration:underline;text-underline-offset:2px}
.wf-clear:hover{color:#f0a48d}
.wf-select{width:100%;padding:.55em .7em;border-radius:10px;font-size:.9rem;color:#fff;
  background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.16)}
.wf-select option{color:#15202c}

.wf-out{min-width:0}
.wf-headline{display:flex;align-items:center;gap:22px;padding:16px 18px;border-radius:16px;
  background:linear-gradient(140deg,color-mix(in srgb,var(--pc,#c79a3a) 18%,rgba(255,255,255,.04)),rgba(255,255,255,.03));
  border:1px solid color-mix(in srgb,var(--pc,#c79a3a) 40%,rgba(255,255,255,.12))}
.wf-ring-wrap{position:relative;width:118px;flex:none}
.wf-ring{width:118px;height:118px;display:block}
.wf-ring-c{position:absolute;inset:0;display:grid;place-content:center;text-align:center}
.wf-ring-c b{font-family:var(--serif);font-size:1.9rem;color:#fff;line-height:1}
.wf-ring-c span{font-size:.68rem;color:var(--on-dark-faint)}
.wf-p-cap{font-size:.74rem;letter-spacing:.1em;color:var(--on-dark-faint)}
.wf-p-name{font-family:var(--serif);font-size:1.55rem;color:#fff;margin:2px 0}
.wf-p-meta{font-size:.88rem;color:var(--on-dark-soft)}
.wf-busy{margin-left:.6em;color:var(--gold-1);font-size:.78rem}

.wf-bars{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:16px}
.wf-bar{display:grid;grid-template-columns:52px 1fr 44px;align-items:center;gap:8px;font-size:.85rem;margin-bottom:7px}
.wf-bar .nm{color:var(--on-dark-soft)}
.wf-bar .nm.top{color:#fff;font-weight:700}
.wf-bar .tr{height:8px;border-radius:999px;background:rgba(255,255,255,.1);overflow:hidden}
.wf-bar .fl{display:block;height:100%;border-radius:999px;background:rgba(255,255,255,.32);transition:width .4s var(--ease)}
.wf-bar .fl.top{background:var(--grad-gold)}
.wf-bar b{text-align:right;color:#fff;font-variant-numeric:tabular-nums;font-size:.84rem}

.wf-deltas{display:flex;flex-wrap:wrap;gap:8px}
.wf-deltas.paper .wf-delta{opacity:.92}
.wf-delta{padding:.4em .85em;border-radius:999px;font-size:.86rem;color:#a9e8c8;
  background:rgba(111,211,167,.13);border:1px solid rgba(111,211,167,.4)}
.wf-delta b{font-family:var(--serif)}
.wf-delta.neg{color:#f3b3a2;background:rgba(240,144,122,.12);border-color:rgba(240,144,122,.38)}

@media (max-width:880px){
  .wf-split{grid-template-columns:1fr}
  .wf-ctls{max-height:none;overflow:visible}
  .wf-headline{flex-direction:column;text-align:center}
  .wf-bars{grid-template-columns:1fr}
  .wf-count{margin-left:0;width:100%}
}
</style>
