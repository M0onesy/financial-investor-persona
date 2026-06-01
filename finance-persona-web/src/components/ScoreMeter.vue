<script setup>
import { ref, onMounted } from 'vue'
const props = defineProps({ score: { type: Number, default: 0 }, label: { type: String, default: '' } })
const shown = ref(0)
onMounted(() => {
  const start = performance.now(), dur = 1100
  const tick = (t) => {
    const p = Math.min(1, (t - start) / dur)
    shown.value = Math.round(props.score * (1 - Math.pow(1 - p, 3)))
    if (p < 1) requestAnimationFrame(tick)
  }
  requestAnimationFrame(tick)
})
</script>
<template>
  <div class="meter">
    <svg viewBox="0 0 120 120" class="ring">
      <circle cx="60" cy="60" r="52" fill="none" stroke="var(--paper-2)" stroke-width="10"/>
      <circle cx="60" cy="60" r="52" fill="none" stroke="url(#g)" stroke-width="10" stroke-linecap="round"
        :stroke-dasharray="2*Math.PI*52" :stroke-dashoffset="2*Math.PI*52*(1-shown/100)"
        transform="rotate(-90 60 60)" style="transition:stroke-dashoffset .1s linear"/>
      <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#1b2a3a"/><stop offset="1" stop-color="#a9762a"/>
      </linearGradient></defs>
    </svg>
    <div class="meter-c">
      <div class="meter-num">{{ shown }}</div>
      <div class="meter-cap faint">/ 100</div>
    </div>
    <div class="meter-label">{{ label }}</div>
  </div>
</template>
<style scoped>
.meter{position:relative;width:160px;text-align:center}
.ring{width:160px;height:160px}
.meter-c{position:absolute;top:64px;left:0;right:0}
.meter-num{font-family:var(--serif);font-weight:900;font-size:2.6rem;line-height:1;color:var(--jade-deep)}
.meter-cap{font-size:.8rem}
.meter-label{margin-top:8px;font-weight:600}
</style>
