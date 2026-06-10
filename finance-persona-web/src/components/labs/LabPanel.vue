<script setup>
defineProps({
  no: { type: String, default: '' },        // 如 "LAB · 01"
  title: { type: String, required: true },
  lede: { type: String, default: '' },      // 一句话说明
  fig: { type: String, default: '' },       // 论文原图文件名(可选,触发 footer 链接)
})
const emit = defineEmits(['fig'])
</script>

<template>
  <section class="lab rise">
    <header class="lab-head">
      <p v-if="no" class="lab-no">{{ no }}</p>
      <h3 class="lab-title">{{ title }}</h3>
      <p v-if="lede" class="lab-lede">{{ lede }}</p>
    </header>
    <div class="lab-body"><slot /></div>
    <footer v-if="fig || $slots.foot" class="lab-foot">
      <slot name="foot" />
      <button v-if="fig" class="lab-figlink" @click="emit('fig', fig)">查看论文原图 ↗</button>
    </footer>
  </section>
</template>

<style scoped>
.lab{position:relative;border-radius:var(--r-xl);overflow:hidden;background:var(--grad-navy);
  color:var(--on-dark);box-shadow:var(--shadow-lg);padding:30px 32px 26px;isolation:isolate}
.lab::before{content:"";position:absolute;inset:0;z-index:-1;opacity:.5;pointer-events:none;
  background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);
  background-size:38px 38px;
  -webkit-mask-image:radial-gradient(circle at 24% 0%,#000,transparent 70%);mask-image:radial-gradient(circle at 24% 0%,#000,transparent 70%)}
.lab::after{content:"";position:absolute;top:0;left:0;right:0;height:3px;background:var(--grad-gold)}

.lab-head{margin-bottom:20px;max-width:72ch}
.lab-no{font-family:var(--display);font-style:italic;color:var(--gold-1);font-size:.88rem;letter-spacing:.14em;
  display:inline-flex;align-items:center;gap:.6em;margin-bottom:6px}
.lab-no::before{content:"";width:24px;height:1.5px;background:var(--grad-gold)}
.lab-title{font-size:1.5rem;color:#fff;line-height:1.3}
.lab-lede{margin-top:8px;color:var(--on-dark-soft);font-size:.98rem;line-height:1.75}

.lab-foot{margin-top:18px;padding-top:14px;border-top:1px solid rgba(255,255,255,.1);
  display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;
  font-size:.85rem;color:var(--on-dark-faint)}
.lab-figlink{margin-left:auto;font-size:.85rem;font-weight:600;color:var(--gold-1);
  text-decoration:underline;text-underline-offset:3px}
.lab-figlink:hover{color:#fff}

@media (max-width:640px){.lab{padding:22px 18px 20px;border-radius:var(--r-lg)}}
</style>
