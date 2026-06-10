<script setup>
import { watch, onUnmounted } from 'vue'
const props = defineProps({
  src: { type: String, default: '' },
  caption: { type: String, default: '' },
})
const emit = defineEmits(['close'])
function onKey(e) { if (e.key === 'Escape') emit('close') }
watch(() => props.src, (v) => {
  if (v) { document.addEventListener('keydown', onKey); document.body.style.overflow = 'hidden' }
  else { document.removeEventListener('keydown', onKey); document.body.style.overflow = '' }
}, { immediate: true })
onUnmounted(() => { document.removeEventListener('keydown', onKey); document.body.style.overflow = '' })
</script>

<template>
  <Teleport to="body">
    <transition name="lb">
      <div v-if="src" class="lb" @click.self="emit('close')" role="dialog" aria-modal="true" aria-label="论文图表大图">
        <figure class="lb-box">
          <img :src="src" :alt="caption || '论文图表'" />
          <figcaption v-if="caption">{{ caption }}</figcaption>
        </figure>
        <button class="lb-x" aria-label="关闭" @click="emit('close')">✕</button>
      </div>
    </transition>
  </Teleport>
</template>

<style scoped>
.lb{position:fixed;inset:0;z-index:200;background:rgba(12,19,28,.86);backdrop-filter:blur(8px);
  display:grid;place-items:center;padding:30px}
.lb-box{max-width:min(1040px,94vw);margin:0}
.lb-box img{width:100%;height:auto;max-height:82vh;object-fit:contain;border-radius:14px;
  background:#fffdf8;padding:12px;box-shadow:0 30px 90px rgba(0,0,0,.5)}
.lb-box figcaption{text-align:center;color:var(--on-dark-soft);font-size:.9rem;margin-top:12px}
.lb-x{position:absolute;top:22px;right:26px;width:42px;height:42px;border-radius:50%;
  background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.25);color:#fff;font-size:1rem;
  transition:all .2s var(--ease)}
.lb-x:hover{background:var(--grad-gold);color:#241a08;border-color:transparent}
.lb-enter-active,.lb-leave-active{transition:opacity .28s var(--ease)}
.lb-enter-from,.lb-leave-to{opacity:0}
</style>
