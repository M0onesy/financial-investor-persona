<script setup>
import { ref } from 'vue'
const props = defineProps({
  node: { type: Object, required: true },
  depth: { type: Number, default: 0 },
})
const open = ref(true)
const leafColor = {
  低: '#f0907a', 中: '#9fc4e8', 高: '#6fd3a7',
  保守: '#8fb7d9', 平衡: '#e9d089', 进取: '#f0907a',
  脆弱: '#f0907a', 韧性充足: '#6fd3a7',
}
</script>

<template>
  <div class="tn" :style="{ '--d': depth }">
    <template v-if="node.leaf">
      <span class="tn-leaf" :style="{ '--lc': leafColor[node.leaf] || '#e9d089' }">→ 判为「{{ node.leaf }}」</span>
    </template>
    <template v-else>
      <button class="tn-q" :aria-expanded="open" @click="open = !open">
        <span class="tn-caret" :class="{ open }">▸</span>{{ node.q }}
      </button>
      <transition name="tnexp">
        <div v-show="open" class="tn-kids">
          <div class="tn-branch">
            <span class="tn-edge yes">是</span>
            <RuleTree :node="node.yes" :depth="depth + 1" />
          </div>
          <div class="tn-branch">
            <span class="tn-edge no">否</span>
            <RuleTree :node="node.no" :depth="depth + 1" />
          </div>
        </div>
      </transition>
    </template>
  </div>
</template>

<script>
export default { name: 'RuleTree' }
</script>

<style scoped>
.tn{font-size:.92rem}
.tn-q{display:inline-flex;align-items:center;gap:.5em;padding:.42em .9em;border-radius:10px;text-align:left;
  background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.16);color:#fff;font-weight:600;
  transition:all .2s var(--ease);line-height:1.5}
.tn-q:hover{border-color:rgba(233,208,137,.55)}
.tn-caret{display:inline-block;color:var(--gold-1);transition:transform .25s var(--ease)}
.tn-caret.open{transform:rotate(90deg)}
.tn-kids{margin:8px 0 2px 14px;padding-left:16px;border-left:1.5px dashed rgba(233,208,137,.35);
  display:flex;flex-direction:column;gap:8px}
.tn-branch{display:flex;align-items:flex-start;gap:10px}
.tn-edge{flex:none;margin-top:.35em;font-size:.72rem;font-weight:700;padding:.12em .6em;border-radius:999px}
.tn-edge.yes{background:rgba(111,211,167,.16);color:#8ee0b8;border:1px solid rgba(111,211,167,.4)}
.tn-edge.no{background:rgba(240,144,122,.13);color:#f0a48d;border:1px solid rgba(240,144,122,.38)}
.tn-leaf{display:inline-block;padding:.35em .85em;border-radius:10px;font-weight:700;color:#0e1925;
  background:linear-gradient(135deg,color-mix(in srgb,var(--lc) 88%,#fff),var(--lc))}
.tnexp-enter-active,.tnexp-leave-active{transition:all .25s var(--ease)}
.tnexp-enter-from,.tnexp-leave-to{opacity:0;transform:translateY(-4px)}
</style>
