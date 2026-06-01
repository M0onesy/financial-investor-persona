<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { store, loadMeta, preloadModel, setAnswer, resetQuiz, compute } from '../store.js'
import ProgressBar from '../components/ProgressBar.vue'

const router = useRouter()
const ready = ref(false)
const error = ref('')
const idx = ref(0)
const dir = ref(1) // 切换方向,用于过渡

const questions = computed(() => store.meta ? store.meta.features : [])
const total = computed(() => questions.value.length)
const q = computed(() => questions.value[idx.value])
const selected = computed(() => store.answers[q.value?.field])

onMounted(async () => {
  try { await loadMeta(); ready.value = true; preloadModel() }
  catch (e) { error.value = e.message || '模型加载失败' }
})

let advancing = false
function goNext() {
  if (idx.value < total.value - 1) {
    dir.value = 1
    idx.value++
    advancing = false
  } else {
    advancing = false
    finish()
  }
}
function choose(value) {
  if (advancing) return
  setAnswer(q.value.field, value)
  advancing = true
  requestAnimationFrame(goNext)
}
function skip() {
  if (advancing) return
  setAnswer(q.value.field, null)
  advancing = true
  requestAnimationFrame(goNext)
}
function back() { if (idx.value > 0) { dir.value = -1; idx.value-- } }

const finishing = ref(false)
async function finish() {
  if (finishing.value) return
  finishing.value = true
  try {
    await compute()
    router.push('/result')
  } catch (e) {
    error.value = e.message || '模型分析失败'
    finishing.value = false
  }
}
function restart() { resetQuiz(); idx.value = 0 }
</script>

<template>
  <main class="quiz">
    <div class="container">
      <!-- 加载 -->
      <div v-if="!ready && !error" class="state">
        <div class="spinner"></div>
        <p class="muted">正在载入 LightGBM 模型…</p>
      </div>
      <div v-else-if="error" class="state">
        <p class="danger">⚠ {{ error }}</p>
        <p class="faint">请确认 model.json 与站点同源部署。</p>
      </div>

      <!-- 结算中 -->
      <div v-else-if="finishing" class="state">
        <div class="spinner"></div>
        <p class="muted">模型正在分析你的回答…</p>
      </div>

      <!-- 问卷 -->
      <div v-else class="quiz-card">
        <div class="quiz-top">
          <button class="back" :disabled="idx===0" @click="back">← 上一题</button>
          <ProgressBar :value="idx+1" :total="total" />
        </div>

        <transition :name="dir>0 ? 'q-next' : 'q-prev'">
          <div :key="q.field" class="q-body">
            <p class="q-no eyebrow">问题 {{ idx+1 }}</p>
            <h2 class="q-title">{{ q.q }}</h2>
            <div class="opts" :class="{ wide: q.opts.length > 6 }">
              <button
                v-for="o in q.opts" :key="o.value"
                class="opt" :class="{ active: selected === o.value }"
                @click="choose(o.value)">
                <span class="opt-dot"></span>{{ o.label }}
              </button>
            </div>
            <div class="q-foot">
              <button class="skip" @click="skip">不确定 / 跳过</button>
            </div>
          </div>
        </transition>
      </div>

      <p v-if="ready && !finishing" class="restart faint" @click="restart">重新开始</p>
    </div>
  </main>
</template>

<style scoped>
.quiz{padding:48px 0 30px;min-height:70vh}
.state{display:flex;flex-direction:column;align-items:center;gap:16px;padding:90px 0}
.spinner{width:42px;height:42px;border:4px solid var(--paper-2);border-top-color:var(--gold);border-radius:50%;animation:spin 1s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.danger{color:var(--danger);font-weight:600}

.quiz-card{position:relative;max-width:680px;margin:0 auto;background:var(--card);border:1px solid var(--line);
  border-radius:var(--r-xl);box-shadow:var(--shadow-lg);padding:34px 34px 26px;overflow:hidden}
.quiz-card::before{content:"";position:absolute;top:0;left:0;right:0;height:3px;background:var(--grad-gold)}
.quiz-top{display:flex;align-items:center;gap:18px;margin-bottom:26px}
.back{font-size:.9rem;color:var(--ink-soft);font-weight:600;white-space:nowrap}
.back:disabled{opacity:.3;cursor:default}
.back:not(:disabled):hover{color:var(--jade)}

.q-no{margin-bottom:6px}
.q-title{font-size:1.5rem;line-height:1.4;margin-bottom:22px}
.opts{display:grid;gap:12px}
.opts.wide{grid-template-columns:1fr 1fr}
.opt{display:flex;align-items:center;gap:12px;text-align:left;padding:15px 18px;border-radius:var(--r);
  border:1.5px solid var(--line);background:var(--paper);font-size:1.02rem;color:var(--ink);
  transition:all .2s var(--ease)}
.opt-dot{width:14px;height:14px;border-radius:50%;border:2px solid var(--ink-faint);flex:none;transition:all .2s}
.opt:hover{border-color:var(--jade);background:#fff;transform:translateX(3px)}
.opt:hover .opt-dot{border-color:var(--jade)}
.opt.active{border-color:var(--jade);background:var(--jade-soft)}
.opt.active .opt-dot{border-color:var(--jade);background:var(--jade);box-shadow:inset 0 0 0 2.5px #fff}

.q-foot{margin-top:20px;text-align:center}
.skip{font-size:.9rem;color:var(--ink-faint);text-decoration:underline;text-underline-offset:3px}
.skip:hover{color:var(--ink-soft)}
.restart{text-align:center;margin-top:22px;cursor:pointer;text-decoration:underline;text-underline-offset:3px;font-size:.88rem}

/* 题目切换过渡 */
.q-next-enter-active,.q-next-leave-active,.q-prev-enter-active,.q-prev-leave-active{transition:opacity .16s var(--ease),transform .16s var(--ease)}
.q-next-enter-from{opacity:0;transform:translateX(26px)}
.q-next-leave-to{opacity:0;transform:translateX(-26px)}
.q-prev-enter-from{opacity:0;transform:translateX(-26px)}
.q-prev-leave-to{opacity:0;transform:translateX(26px)}

@media (max-width:560px){
  .quiz-card{padding:24px 20px}
  .q-title{font-size:1.28rem}
  .opts.wide{grid-template-columns:1fr}
}
</style>
