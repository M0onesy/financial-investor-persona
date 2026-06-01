import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const webDir = path.resolve(here, '..')
const modelPath = process.argv[2] || path.join(webDir, 'public', 'model.json')
const casesPath = process.argv[3] || path.join(here, 'export', 'validation_cases.json')
const { predictAll } = await import(pathToFileURL(path.join(webDir, 'src', 'rf.js')).href)

const model = JSON.parse(fs.readFileSync(modelPath, 'utf8'))
const payload = JSON.parse(fs.readFileSync(casesPath, 'utf8'))

let maxDiff = 0
let mismatches = 0
for (const [index, item] of payload.cases.entries()) {
  const actual = predictAll(model, item.answers)
  for (const task of ['literacy', 'risk', 'resilience']) {
    const key = task === 'resilience' ? 'res' : task === 'literacy' ? 'lit' : 'risk'
    const expected = item.predictions[task]
    const got = actual[key]
    if (got.label !== expected.label) {
      mismatches += 1
      console.error(`[case ${index}] ${task} label mismatch: expected ${expected.label}, got ${got.label}`)
    }
    for (let i = 0; i < expected.probs.length; i += 1) {
      const diff = Math.abs(got.probs[i] - expected.probs[i])
      if (diff > maxDiff) maxDiff = diff
      if (diff > 1e-5) {
        mismatches += 1
        console.error(`[case ${index}] ${task} prob[${i}] mismatch: expected ${expected.probs[i]}, got ${got.probs[i]}`)
      }
    }
  }
}

if (mismatches > 0) {
  console.error(`[validate_model] failed: ${mismatches} mismatch(es), max diff ${maxDiff}`)
  process.exit(1)
}

console.log(`[validate_model] ok: ${payload.cases.length} cases, max diff ${maxDiff}`)
