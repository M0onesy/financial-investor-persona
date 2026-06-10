// 校验所有 .vue:解析 SFC,编译 <script setup> 与 <template>,输出错误。
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'

const roots = ['src/views', 'src/components', 'src/components/labs']
const files = []
for (const r of roots) {
  for (const f of readdirSync(r)) {
    const p = join(r, f)
    if (statSync(p).isFile() && f.endsWith('.vue')) files.push(p)
  }
}
files.push('src/App.vue')

let bad = 0
for (const file of files) {
  const source = readFileSync(file, 'utf8')
  const { descriptor, errors } = parse(source, { filename: file })
  const errs = [...errors]
  let bindings
  try {
    const sc = compileScript(descriptor, { id: 'x' })
    bindings = sc.bindings
  } catch (e) { errs.push(e) }
  if (descriptor.template) {
    const t = compileTemplate({
      source: descriptor.template.content,
      filename: file,
      id: 'x',
      compilerOptions: { bindingMetadata: bindings },
    })
    errs.push(...t.errors)
  }
  if (errs.length) {
    bad++
    console.log(`✗ ${file}`)
    for (const e of errs) console.log('   ', String(e.message || e).split('\n')[0])
  } else {
    console.log(`✓ ${file}`)
  }
}
console.log(bad ? `\n${bad} 个文件有错误` : '\n全部通过')
process.exit(bad ? 1 : 0)
