import { reactive } from 'vue'
import { predictAll } from './rf.js'

const KEY = 'fp_state_v1'
const saved = (() => { try { return JSON.parse(sessionStorage.getItem(KEY)) || {} } catch { return {} } })()

export const store = reactive({
  meta: null,
  model: null,
  loading: false,
  metaLoading: false,
  answers: saved.answers || {},
  result: saved.result || null,
})

let metaPromise = null
let modelPromise = null

function persist() {
  try { sessionStorage.setItem(KEY, JSON.stringify({ answers: store.answers, result: store.result })) } catch {}
}

function metaFromModel(model) {
  const tasks = {}
  for (const [key, task] of Object.entries(model.tasks || {})) {
    const { folds, ...summary } = task
    tasks[key] = summary
  }
  return {
    version: model.version,
    kind: 'calibrated_lightgbm_pipeline_meta',
    generated_from: model.generated_from,
    meta: model.meta,
    features: model.features,
    tasks,
    persona_grid: model.persona_grid,
    resilience_levels: model.resilience_levels,
  }
}

async function fetchJson(file) {
  const url = import.meta.env.BASE_URL + file
  const res = await fetch(url)
  if (!res.ok) throw new Error(`${file} 加载失败:${res.status}`)
  return res.json()
}

export async function loadMeta() {
  if (store.meta) return store.meta
  if (metaPromise) return metaPromise
  store.metaLoading = true
  metaPromise = fetchJson('model-meta.json')
    .catch(async () => {
      const model = await loadModel()
      return metaFromModel(model)
    })
    .then(meta => {
      store.meta = meta
      return meta
    })
    .catch(err => {
      metaPromise = null
      throw err
    })
    .finally(() => { store.metaLoading = false })
  return metaPromise
}

export async function loadModel() {
  if (store.model) return store.model
  if (modelPromise) return modelPromise
  store.loading = true
  modelPromise = fetchJson('model.json')
    .then(model => {
      store.model = model
      if (!store.meta) store.meta = metaFromModel(model)
      return model
    })
    .catch(err => {
      modelPromise = null
      throw err
    })
    .finally(() => { store.loading = false })
  return modelPromise
}

export function preloadModel() {
  loadModel().catch(() => {})
}

export function setAnswer(field, value) { store.answers[field] = value; persist() }
export function resetQuiz() { store.answers = {}; store.result = null; persist() }

export async function compute() {
  const model = await loadModel()
  store.result = predictAll(model, store.answers)
  persist()
  return store.result
}
