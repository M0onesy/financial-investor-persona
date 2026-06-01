<script setup>
import { ref, onMounted } from 'vue'
const props = defineProps({ value: { type: String, required: true } })
const display = ref(props.value)
onMounted(() => {
  const pure = props.value.replace(/,/g, '')
  if (!/^\d+$/.test(pure)) { display.value = props.value; return }   // 非纯数字:静态显示
  const target = parseInt(pure, 10); const dur = 1400; const start = performance.now()
  const fmt = (n) => n.toLocaleString('en-US')
  const tick = (t) => {
    const p = Math.min(1, (t - start) / dur)
    const eased = 1 - Math.pow(1 - p, 3)
    display.value = fmt(Math.round(target * eased))
    if (p < 1) requestAnimationFrame(tick)
  }
  display.value = '0'; requestAnimationFrame(tick)
})
</script>
<template><span>{{ display }}</span></template>
