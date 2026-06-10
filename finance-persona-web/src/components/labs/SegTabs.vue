<script setup>
defineProps({
  options: { type: Array, required: true },   // [{ key, label }]
  modelValue: { type: [String, Number], required: true },
  small: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue'])
</script>

<template>
  <div class="seg" :class="{ small }" role="tablist">
    <button v-for="o in options" :key="o.key" role="tab"
      class="seg-btn" :class="{ on: modelValue === o.key }"
      :aria-selected="modelValue === o.key"
      @click="emit('update:modelValue', o.key)">{{ o.label }}</button>
  </div>
</template>

<style scoped>
.seg{display:inline-flex;gap:4px;padding:4px;border-radius:999px;
  background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12)}
.seg-btn{padding:.42em 1.05em;border-radius:999px;font-size:.92rem;font-weight:600;
  color:var(--on-dark-soft);transition:all .22s var(--ease);white-space:nowrap}
.seg-btn:hover{color:#fff}
.seg-btn.on{background:var(--grad-gold);color:#241a08;box-shadow:0 4px 14px rgba(199,154,58,.35)}
.seg.small .seg-btn{padding:.32em .8em;font-size:.84rem}
</style>
