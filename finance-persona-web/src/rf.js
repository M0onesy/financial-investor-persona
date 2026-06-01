// 纯前端 LightGBM + isotonic 校准推理。模型结构由 model-export/export_model.py 导出。
function asNumber(value) {
  if (value === null || value === undefined || value === "") return NaN
  const n = Number(value)
  return Number.isFinite(n) ? n : NaN
}

function asCategory(value, fallback) {
  if (value === null || value === undefined || value === "") return fallback
  return String(value).trim()
}

export function encodeFold(fold, answers) {
  const pre = fold.preprocess
  const out = []

  pre.numeric.columns.forEach((field, i) => {
    let x = asNumber(answers[field])
    if (Number.isNaN(x)) x = pre.numeric.impute[i]
    out.push((x - pre.numeric.mean[i]) / pre.numeric.scale[i])
  })

  pre.categorical.columns.forEach((field, i) => {
    const x = asCategory(answers[field], pre.categorical.impute[i])
    for (const cat of pre.categorical.categories[i]) out.push(x === cat ? 1 : 0)
  })

  return out
}

function evalTree(node, vec) {
  if (typeof node === "number") return node
  const [feature, threshold, defaultLeft, left, right] = node
  const value = vec[feature]
  if (Number.isNaN(value)) return evalTree(defaultLeft ? left : right, vec)
  return evalTree(value <= threshold ? left : right, vec)
}

function sigmoid(x) {
  if (x >= 0) {
    const z = Math.exp(-x)
    return 1 / (1 + z)
  }
  const z = Math.exp(x)
  return z / (1 + z)
}

function softmax(raw) {
  const m = Math.max(...raw)
  const exp = raw.map(x => Math.exp(x - m))
  const total = exp.reduce((a, b) => a + b, 0)
  return exp.map(x => x / total)
}

function boosterProba(booster, vec) {
  const rawDim = booster.raw_dim
  const raw = new Array(rawDim).fill(0)
  booster.trees.forEach((tree, i) => {
    raw[rawDim === 1 ? 0 : i % rawDim] += evalTree(tree, vec)
  })
  if (rawDim === 1) {
    const p = sigmoid(raw[0])
    return [1 - p, p]
  }
  return softmax(raw)
}

function isotonic(calibrator, x) {
  const xs = calibrator.x
  const ys = calibrator.y
  if (x <= xs[0]) return ys[0]
  const last = xs.length - 1
  if (x >= xs[last]) return ys[last]

  let lo = 0
  let hi = last
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1
    if (xs[mid] <= x) lo = mid
    else hi = mid
  }
  const span = xs[hi] - xs[lo]
  if (span === 0) return ys[lo]
  return ys[lo] + ((x - xs[lo]) / span) * (ys[hi] - ys[lo])
}

function predictFold(task, fold, answers) {
  const vec = encodeFold(fold, answers)
  const base = boosterProba(fold.booster, vec)
  const proba = new Array(task.classes.length).fill(0)

  if (task.classes.length === 2) {
    const positive = fold.booster.classes[1]
    const positiveIndex = task.classes.indexOf(positive)
    const p = isotonic(fold.calibrators[0], base[1])
    proba[positiveIndex] = p
    proba[1 - positiveIndex] = 1 - p
    return proba
  }

  fold.calibrators.forEach((calibrator, i) => {
    const classIndex = task.classes.indexOf(fold.booster.classes[i])
    proba[classIndex] = isotonic(calibrator, base[i])
  })
  const total = proba.reduce((a, b) => a + b, 0)
  return total === 0 ? proba.map(() => 1 / proba.length) : proba.map(p => p / total)
}

export function predictTask(model, taskName, answers) {
  const task = model.tasks[taskName]
  const probs = new Array(task.classes.length).fill(0)
  task.folds.forEach(fold => {
    const foldProbs = predictFold(task, fold, answers)
    for (let i = 0; i < probs.length; i += 1) probs[i] += foldProbs[i]
  })
  for (let i = 0; i < probs.length; i += 1) probs[i] /= task.folds.length

  let best = 0
  for (let i = 1; i < probs.length; i += 1) if (probs[i] > probs[best]) best = i
  return { classes: task.classes, probs, label: task.classes[best] }
}

export function predictAll(model, answers) {
  const lit = predictTask(model, "literacy", answers)
  const risk = predictTask(model, "risk", answers)
  const res = predictTask(model, "resilience", answers)
  const persona = model.persona_grid[`${lit.label}|${risk.label}`]
  const fitIdx = res.classes.indexOf("韧性充足")
  const score = Math.round((fitIdx >= 0 ? res.probs[fitIdx] : 0) * 100)
  return { lit, risk, res, persona, resilienceScore: score }
}
