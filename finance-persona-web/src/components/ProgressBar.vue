<script setup>
defineProps({ value: { type: Number, default: 0 }, total: { type: Number, default: 1 } })
</script>
<template>
  <div class="pb">
    <div class="pb-track"><div class="pb-fill" :style="{ width: (value/total*100)+'%' }"></div></div>
    <div class="pb-label faint">{{ value }} / {{ total }}</div>
  </div>
</template>
<style scoped>
.pb{display:flex;align-items:center;gap:14px}
.pb-track{flex:1;height:7px;background:var(--paper-2);border-radius:999px;overflow:hidden}
.pb-fill{height:100%;background:var(--grad-gold);border-radius:999px;transition:width .18s var(--ease)}
.pb-label{font-size:.85rem;font-weight:600;min-width:48px;text-align:right;font-variant-numeric:tabular-nums}
</style>
