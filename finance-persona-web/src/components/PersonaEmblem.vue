<script setup>
// 9 种原创矢量徽标,按 emblem 类型渲染,颜色由 color 控制。
defineProps({
  emblem: { type: String, required: true },
  color: { type: String, default: '#1b2a3a' },
  size: { type: Number, default: 96 }
})
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 100 100" :style="{ color }" class="emblem" aria-hidden="true">
    <!-- 火箭 操盘策略家 -->
    <g v-if="emblem === 'rocket'" fill="currentColor">
      <path d="M50 14 C58 24 60 38 60 50 L40 50 C40 38 42 24 50 14 Z"/>
      <path d="M40 50 L28 62 L40 58 Z"/><path d="M60 50 L72 62 L60 58 Z"/>
      <circle cx="50" cy="40" r="6" fill="#fffdf8"/>
      <path d="M44 58 L56 58 L50 78 Z" fill="#e9b949"/>
    </g>
    <!-- 天平 稳健配置师 -->
    <g v-else-if="emblem === 'scale'" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round">
      <line x1="50" y1="22" x2="50" y2="76"/><line x1="26" y1="30" x2="74" y2="30"/>
      <circle cx="50" cy="24" r="4" fill="currentColor" stroke="none"/>
      <path d="M26 30 A12 12 0 0 0 38 42 A12 12 0 0 0 26 30 Z" fill="currentColor" stroke="none" opacity=".9"/>
      <path d="M74 30 A12 12 0 0 0 62 42 A12 12 0 0 0 74 30 Z" fill="currentColor" stroke="none" opacity=".9"/>
      <line x1="38" y1="78" x2="62" y2="78"/>
    </g>
    <!-- 盾牌 财富守护者 -->
    <g v-else-if="emblem === 'shield'">
      <path d="M50 16 L78 26 L78 50 C78 66 66 78 50 84 C34 78 22 66 22 50 L22 26 Z" fill="currentColor"/>
      <path d="M40 50 L48 58 L62 40" fill="none" stroke="#fffdf8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
    <!-- 上升箭头+柱 成长冲锋者 -->
    <g v-else-if="emblem === 'uparrow'">
      <rect x="24" y="56" width="12" height="22" rx="2" fill="currentColor" opacity=".55"/>
      <rect x="42" y="46" width="12" height="32" rx="2" fill="currentColor" opacity=".75"/>
      <rect x="60" y="36" width="12" height="42" rx="2" fill="currentColor"/>
      <path d="M24 50 L70 24" fill="none" stroke="#e9b949" stroke-width="5" stroke-linecap="round"/>
      <path d="M58 22 L72 22 L72 36" fill="none" stroke="#e9b949" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
    <!-- 阴阳 平衡实践派 -->
    <g v-else-if="emblem === 'yinyang'">
      <circle cx="50" cy="50" r="30" fill="currentColor"/>
      <path d="M50 20 A15 15 0 0 1 50 50 A15 15 0 0 0 50 80 A30 30 0 0 1 50 20 Z" fill="#fffdf8"/>
      <circle cx="50" cy="35" r="5" fill="#fffdf8"/><circle cx="50" cy="65" r="5" fill="currentColor"/>
    </g>
    <!-- 储蓄罐 谨慎储蓄者 -->
    <g v-else-if="emblem === 'piggy'" fill="currentColor">
      <ellipse cx="48" cy="52" rx="26" ry="19"/>
      <circle cx="70" cy="50" r="7"/><circle cx="71" cy="50" r="2.4" fill="#fffdf8"/>
      <path d="M30 38 L42 38 L36 28 Z"/>
      <rect x="44" y="33" width="8" height="4" rx="2" fill="#e9b949"/>
      <rect x="36" y="68" width="5" height="8" rx="2"/><rect x="54" y="68" width="5" height="8" rx="2"/>
      <circle cx="40" cy="50" r="2.4" fill="#fffdf8"/>
    </g>
    <!-- 骰子 莽撞探险家 -->
    <g v-else-if="emblem === 'dice'">
      <rect x="28" y="28" width="44" height="44" rx="10" fill="currentColor"/>
      <g fill="#fffdf8"><circle cx="40" cy="40" r="4.2"/><circle cx="60" cy="40" r="4.2"/><circle cx="50" cy="50" r="4.2"/><circle cx="40" cy="60" r="4.2"/><circle cx="60" cy="60" r="4.2"/></g>
    </g>
    <!-- 书 摸索学习者 -->
    <g v-else-if="emblem === 'book'">
      <path d="M50 32 L24 38 L24 70 L50 64 Z" fill="currentColor"/>
      <path d="M50 32 L76 38 L76 70 L50 64 Z" fill="currentColor" opacity=".8"/>
      <g stroke="#fffdf8" stroke-width="2.4" stroke-linecap="round">
        <line x1="30" y1="44" x2="44" y2="41"/><line x1="30" y1="52" x2="44" y2="49"/>
        <line x1="56" y1="41" x2="70" y2="44"/><line x1="56" y1="49" x2="70" y2="52"/>
      </g>
    </g>
    <!-- 幼苗 保本新手 -->
    <g v-else-if="emblem === 'seedling'">
      <rect x="47" y="48" width="6" height="28" rx="3" fill="#8a6a3a"/>
      <path d="M50 52 C50 38 64 34 72 34 C72 48 60 52 50 52 Z" fill="currentColor"/>
      <path d="M50 56 C50 44 38 40 30 40 C30 52 40 58 50 56 Z" fill="currentColor" opacity=".85"/>
      <path d="M34 76 L66 76 L62 70 L38 70 Z" fill="#c9a978"/>
    </g>
  </svg>
</template>

<style scoped>
.emblem{display:block}
</style>
