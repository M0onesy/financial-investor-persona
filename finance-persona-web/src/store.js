import { reactive } from 'vue'
import { predictAll } from './rf.js'

const KEY = 'fp_state_v1'
const saved = (() => { try { return JSON.parse(sessionStorage.getItem(KEY)) || {} } catch { return {} } })()

export const store = reactive({
  model: null,
  loading: false,
  answers: saved.answers || {},
  result: saved.result || null,
})

function persist() {
  try { sessionStorage.setItem(KEY, JSON.stringify({ answers: store.answers, result: store.result })) } catch {}
}

export async function loadModel() {
  if (store.model) return store.model
  store.loading = true
  const url = import.meta.env.BASE_URL + 'model.json'
  const res = await fetch(url)
  if (!res.ok) throw new Error('模型加载失败:' + res.status)
  store.model = await res.json()
  store.loading = false
  return store.model
}

export function setAnswer(field, value) { store.answers[field] = value; persist() }
export function resetQuiz() { store.answers = {}; store.result = null; persist() }

export async function compute() {
  const model = await loadModel()
  store.result = predictAll(model, store.answers)
  persist()
  return store.result
}
